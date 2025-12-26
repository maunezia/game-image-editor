import pygame
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageDraw, ImageFont
import os
import subprocess
import json

# --- Configurações da Aplicação ---
GUI_WIDTH, GUI_HEIGHT = 1280, 720
CONTROLS_WIDTH, PANEL_X, PANEL_Y = 320, 20, 20
PREVIEW_ASPECT_RATIO = 16 / 9
available_width = GUI_WIDTH - CONTROLS_WIDTH - (PANEL_X * 3)
available_height = GUI_HEIGHT - (PANEL_Y * 2)
if (available_width / PREVIEW_ASPECT_RATIO) <= available_height:
    PREVIEW_WIDTH, PREVIEW_HEIGHT = available_width, int(available_width / PREVIEW_ASPECT_RATIO)
else:
    PREVIEW_HEIGHT, PREVIEW_WIDTH = available_height, int(available_height * PREVIEW_ASPECT_RATIO)
PREVIEW_X, PREVIEW_Y = CONTROLS_WIDTH + (PANEL_X * 2), (GUI_HEIGHT - PREVIEW_HEIGHT) // 2
COMPOSITION_WIDTH, COMPOSITION_HEIGHT = 1920, 1080

try:
    FONT_PATH = "arial.ttf"
    if not os.path.exists(FONT_PATH): FONT_PATH = pygame.font.get_default_font()
    FONT_SM, FONT_MD = pygame.font.Font(FONT_PATH, 16), pygame.font.Font(FONT_PATH, 20)
    PIL_FONT = ImageFont.truetype(FONT_PATH, 40)
except Exception:
    pygame.font.init()
    FONT_PATH, FONT_SM, FONT_MD, PIL_FONT = pygame.font.get_default_font(), pygame.font.Font(None, 20), pygame.font.Font(None, 26), ImageFont.load_default()

COLOR_BG, COLOR_PANEL_BG, COLOR_TEXT = (40, 40, 40), (60, 60, 60), (230, 230, 230)
COLOR_ACCENT, COLOR_HOVER, COLOR_SUCCESS = (232, 90, 79), (100, 150, 255), (80, 170, 120)

tk_root = tk.Tk()
tk_root.withdraw()

class ImageAsset:
    def __init__(self, key, display_name, pos_percent, initial_size_comp, movable=True):
        self.key, self.display_name, self.movable = key, display_name, movable
        self.path, self.pil_img, self.preview_img, self.thumbnail_surf = None, None, None, None
        self.x_percent, self.y_percent = pos_percent[0], pos_percent[1]
        self.size_w_comp = initial_size_comp
        self.rect_on_preview = pygame.Rect(0, 0, 0, 0)
        self.is_dragging, self.is_hovered = False, False
    def load_image(self, path, thumb_size=(160, 90)):
        if not path or not os.path.exists(path): self.path, self.pil_img, self.preview_img, self.thumbnail_surf = None, None, None, None; return
        self.path = path
        try:
            self.pil_img = Image.open(self.path).convert("RGBA"); self.create_preview_surface()
            thumb_pil = self.pil_img.copy(); thumb_pil.thumbnail(thumb_size, Image.Resampling.LANCZOS)
            self.thumbnail_surf = pygame.image.fromstring(thumb_pil.tobytes(), thumb_pil.size, thumb_pil.mode).convert_alpha()
        except Exception as e: print(f"Erro ao carregar {self.display_name}: {e}"); self.path = None
    def create_preview_surface(self):
        if not self.pil_img: self.preview_img = None; return
        scale_x = PREVIEW_WIDTH / COMPOSITION_WIDTH
        preview_w, aspect_ratio = int(self.size_w_comp * scale_x), self.pil_img.height / self.pil_img.width
        preview_h = int(preview_w * aspect_ratio)
        if preview_w < 1 or preview_h < 1: return
        resized_img = self.pil_img.copy().resize((preview_w, preview_h), Image.Resampling.LANCZOS)
        self.preview_img = pygame.image.fromstring(resized_img.tobytes(), resized_img.size, resized_img.mode).convert_alpha()
        self.clamp_position()
    def clamp_position(self):
        if not self.preview_img: return
        width_percent = (self.preview_img.get_width() / PREVIEW_WIDTH) * 100
        height_percent = (self.preview_img.get_height() / PREVIEW_HEIGHT) * 100
        self.x_percent = max(0, min(self.x_percent, 100 - width_percent))
        self.y_percent = max(0, min(self.y_percent, 100 - height_percent))
    def update_size(self, factor):
        if not self.movable or not self.pil_img: return
        min_size, asset_aspect = 50, self.pil_img.height / self.pil_img.width
        comp_aspect = COMPOSITION_HEIGHT / COMPOSITION_WIDTH
        max_w_comp = (COMPOSITION_HEIGHT / asset_aspect) if asset_aspect > comp_aspect else COMPOSITION_WIDTH
        self.size_w_comp = max(min_size, min(self.size_w_comp * factor, max_w_comp))
        self.create_preview_surface()
    def draw(self, surface):
        if not self.preview_img: return
        self.rect_on_preview.x = PREVIEW_X + int((self.x_percent/100)*PREVIEW_WIDTH)
        self.rect_on_preview.y = PREVIEW_Y + int((self.y_percent/100)*PREVIEW_HEIGHT)
        self.rect_on_preview.size = self.preview_img.get_size()
        surface.blit(self.preview_img, self.rect_on_preview)
        if self.is_dragging: pygame.draw.rect(surface, COLOR_ACCENT, self.rect_on_preview, 3)
        elif self.is_hovered and self.movable: pygame.draw.rect(surface, COLOR_HOVER, self.rect_on_preview, 2)
    def handle_mouse_event(self, event, mouse_pos):
        if not self.movable or not self.preview_img: self.is_hovered = False; return False
        self.is_hovered = self.rect_on_preview.collidepoint(mouse_pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered: self.is_dragging = True; return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1: self.is_dragging = False
        if event.type == pygame.MOUSEMOTION and self.is_dragging:
            self.x_percent += (event.rel[0]/PREVIEW_WIDTH)*100; self.y_percent += (event.rel[1]/PREVIEW_HEIGHT)*100
            self.clamp_position(); return True
        return self.is_hovered

def is_tool(name):
    """Verifica se um programa existe no PATH do sistema."""
    from shutil import which
    return which(name) is not None

class FileSelector:
    def __init__(self, y_pos, label, asset):
        self.rect = pygame.Rect(PANEL_X, y_pos, CONTROLS_WIDTH, 30)
        self.thumb_rect = pygame.Rect(PANEL_X+(CONTROLS_WIDTH-160)//2, y_pos+35, 160, 90)
        self.label, self.asset, self.button_text, self.color = label, asset, f"Selecionar {label}", (80,80,80)

    def select_file(self):
        file_path = None
        # --- LÓGICA DE SELEÇÃO DE ARQUIVO CORRIGIDA ---
        if is_tool("zenity"):
            result = subprocess.run(["zenity", "--file-selection", f"--title=Selecione {self.label}", "--file-filter=Imagens (png jpg) | *.png *.jpg", "--file-filter=Todos | *"], capture_output=True, text=True)
            if result.returncode == 0: # 0 = OK, 1 = Cancel
                file_path = result.stdout.strip()
        elif is_tool("kdialog"):
            result = subprocess.run(["kdialog", "--getopenfilename", ".", "Image files (*.png *.jpg)|All files (*)"], capture_output=True, text=True)
            if result.returncode == 0:
                file_path = result.stdout.strip()
        else: # Fallback para tkinter
            print("Zenity/KDialog não encontrado, usando Tkinter.")
            file_path = filedialog.askopenfilename(title=f"Selecione {self.label}", filetypes=[("Image files", "*.png *.jpg"), ("All files", "*.*")])
        
        if file_path: self.asset.load_image(file_path, self.thumb_rect.size)

    def draw(self, screen):
        pygame.draw.rect(screen, COLOR_SUCCESS if self.asset.path else self.color, self.rect, border_radius=5)
        text_surf = FONT_SM.render(self.button_text, True, COLOR_TEXT); screen.blit(text_surf, text_surf.get_rect(center=self.rect.center))
        pygame.draw.rect(screen, (30,30,30), self.thumb_rect)
        if self.asset.thumbnail_surf:
            screen.blit(self.asset.thumbnail_surf, self.asset.thumbnail_surf.get_rect(center=self.thumb_rect.center))
        else:
            placeholder_text = FONT_SM.render("Sem Imagem", True, (150,150,150)); screen.blit(placeholder_text, placeholder_text.get_rect(center=self.thumb_rect.center))
        pygame.draw.rect(screen, (80,80,80), self.thumb_rect, 1, border_radius=3)
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos): self.select_file(); return True
        return False

class Button:
    def __init__(self, rect, text, action, color=COLOR_ACCENT):
        self.rect, self.text, self.action, self.color = pygame.Rect(rect), text, action, color
    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect, border_radius=8)
        text_surf = FONT_MD.render(self.text, True, COLOR_TEXT); screen.blit(text_surf, text_surf.get_rect(center=self.rect.center))
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos): self.action(); return True
        return False

class TextInput:
    def __init__(self, rect, initial_text):
        self.rect, self.text, self.active, self.cursor_timer = pygame.Rect(rect), initial_text, False, 0
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN: self.active = self.rect.collidepoint(event.pos)
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE: self.text = self.text[:-1]
            else: self.text += event.unicode
            return True
        return False
    def draw(self, screen):
        pygame.draw.rect(screen, (70,70,70) if self.active else (50,50,50), self.rect)
        pygame.draw.rect(screen, COLOR_HOVER if self.active else (80,80,80), self.rect, 2)
        text_surf = FONT_SM.render(self.text, True, COLOR_TEXT); screen.blit(text_surf, (self.rect.x+5, self.rect.y+5))
        if self.active and (pygame.time.get_ticks()//500)%2 == 0:
            cursor_pos = self.rect.x+5 + text_surf.get_width()
            pygame.draw.line(screen, COLOR_TEXT, (cursor_pos, self.rect.y+5), (cursor_pos, self.rect.y+self.rect.height-5))

def main():
    pygame.init()
    screen = pygame.display.set_mode((GUI_WIDTH, GUI_HEIGHT))
    pygame.display.set_caption("Game Image Composer V14 - Template Editor")
    clock = pygame.time.Clock()
    assets = {
        'screenshot': ImageAsset('screenshot',"Screenshot",(0,0),1920,movable=False),
        'cover': ImageAsset('cover',"Capa",(10,20),450), 'name': ImageAsset('name',"Nome",(35,5),800),
        'logo': ImageAsset('logo',"Logo",(88,75),150),
    }
    drawing_order = ['cover', 'name', 'logo']
    gui_components, y_offset = [], PANEL_Y + 40
    for key in ['screenshot'] + drawing_order:
        gui_components.append(FileSelector(y_offset, assets[key].display_name, assets[key])); y_offset += 130
    description_input = TextInput((PANEL_X, y_offset, CONTROLS_WIDTH, 30), "Um texto de exemplo cativante!")
    gui_components.append(description_input)

    def save_template_action():
        template_data = {"drawing_order": drawing_order, "description_text": description_input.text, "assets": {}}
        for key, asset in assets.items():
            template_data["assets"][key] = {"path": asset.path, "x_percent": asset.x_percent, "y_percent": asset.y_percent, "size_w_comp": asset.size_w_comp}
        save_path = filedialog.asksaveasfilename(defaultextension=".json", initialfile="template.json", filetypes=[("JSON files", "*.json")])
        if save_path:
            with open(save_path, 'w', encoding='utf-8') as f: json.dump(template_data, f, ensure_ascii=False, indent=4)
            print(f"SUCESSO: Template salvo em {save_path}")

    def load_template_action():
        nonlocal drawing_order
        load_path = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if not load_path: return
        with open(load_path, 'r', encoding='utf-8') as f: template_data = json.load(f)
        drawing_order = template_data.get("drawing_order", drawing_order)
        description_input.text = template_data.get("description_text", "")
        for key, asset_data in template_data.get("assets", {}).items():
            if key in assets:
                asset = assets[key]
                asset.x_percent, asset.y_percent = asset_data.get("x_percent",asset.x_percent), asset_data.get("y_percent",asset.y_percent)
                asset.size_w_comp = asset_data.get("size_w_comp", asset.size_w_comp)
                asset.load_image(asset_data.get("path"))
        print(f"Template {load_path} carregado.")

    button_h = 40
    save_button = Button((PANEL_X, GUI_HEIGHT-button_h-PANEL_Y, CONTROLS_WIDTH//2-5, button_h), "Salvar JSON", save_template_action, COLOR_SUCCESS)
    load_button = Button((PANEL_X+CONTROLS_WIDTH//2+5, GUI_HEIGHT-button_h-PANEL_Y, CONTROLS_WIDTH//2-5, button_h), "Carregar JSON", load_template_action)
    gui_components.extend([save_button, load_button])
    running, dragged_asset = True, None
    while running:
        mouse_pos, current_hovered_asset = pygame.mouse.get_pos(), None
        for key in reversed(drawing_order):
            if assets[key].handle_mouse_event(pygame.event.Event(pygame.USEREVENT), mouse_pos): current_hovered_asset = assets[key]; break
        for asset in assets.values():
            if asset is not current_hovered_asset: asset.is_hovered = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            handled = False
            for component in gui_components:
                if component.handle_event(event): handled = True; break
            if handled: continue
            if event.type == pygame.KEYDOWN and current_hovered_asset:
                mods = pygame.key.get_mods()
                if mods & pygame.KMOD_CTRL:
                    if event.key in (pygame.K_PLUS, pygame.K_EQUALS): current_hovered_asset.update_size(1.1)
                    elif event.key == pygame.K_MINUS: current_hovered_asset.update_size(0.9)
                elif event.key == pygame.K_PAGEUP:
                    idx = drawing_order.index(current_hovered_asset.key)
                    if idx < len(drawing_order) - 1: drawing_order[idx], drawing_order[idx+1] = drawing_order[idx+1], drawing_order[idx]
                elif event.key == pygame.K_PAGEDOWN:
                    idx = drawing_order.index(current_hovered_asset.key)
                    if idx > 0: drawing_order[idx], drawing_order[idx-1] = drawing_order[idx-1], drawing_order[idx]
            if dragged_asset:
                dragged_asset.handle_mouse_event(event, mouse_pos)
                if not dragged_asset.is_dragging: dragged_asset = None
                continue
            if current_hovered_asset and current_hovered_asset.handle_mouse_event(event, mouse_pos) and current_hovered_asset.is_dragging:
                dragged_asset = current_hovered_asset
        screen.fill(COLOR_BG)
        panel_rect = pygame.Rect(0,0,CONTROLS_WIDTH+PANEL_X,GUI_HEIGHT)
        pygame.draw.rect(screen, COLOR_PANEL_BG, panel_rect)
        title_surf = FONT_MD.render("Editor de Template", True, COLOR_TEXT); screen.blit(title_surf, title_surf.get_rect(center=(panel_rect.centerx, PANEL_Y+15)))
        desc_label_surf = FONT_SM.render("Texto da Descrição:", True, COLOR_TEXT); screen.blit(desc_label_surf, (PANEL_X, description_input.rect.y-20))
        for component in gui_components: component.draw(screen)
        preview_bg_rect = pygame.Rect(PREVIEW_X, PREVIEW_Y, PREVIEW_WIDTH, PREVIEW_HEIGHT)
        if assets['screenshot'].pil_img:
            # Re-otimização, usar a preview pré-renderizada da screenshot se existir
            if assets['screenshot'].thumbnail_surf:
                 screen.blit(pygame.transform.smoothscale(assets['screenshot'].thumbnail_surf, preview_bg_rect.size), preview_bg_rect)
            else: # fallback
                 screen.blit(pygame.transform.smoothscale(assets['screenshot'].pil_img.copy().resize(preview_bg_rect.size, Image.Resampling.NEAREST), preview_bg_rect.size), preview_bg_rect)
        else: pygame.draw.rect(screen, (20,20,20), preview_bg_rect)
        for key in drawing_order: assets[key].draw(screen)
        pygame.draw.rect(screen, (0,0,0), preview_bg_rect, 2)
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()

if __name__ == '__main__':
    main()
