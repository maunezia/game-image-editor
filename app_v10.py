import pygame
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageDraw, ImageFont
import os
import subprocess

# --- Configurações da Aplicação ---
GUI_WIDTH = 1280
GUI_HEIGHT = 720
CONTROLS_WIDTH = 320
PANEL_X = 20
PANEL_Y = 20

PREVIEW_ASPECT_RATIO = 16 / 9
available_width = GUI_WIDTH - CONTROLS_WIDTH - (PANEL_X * 3)
available_height = GUI_HEIGHT - (PANEL_Y * 2)

if (available_width / PREVIEW_ASPECT_RATIO) <= available_height:
    PREVIEW_WIDTH = available_width
    PREVIEW_HEIGHT = int(available_width / PREVIEW_ASPECT_RATIO)
else:
    PREVIEW_HEIGHT = available_height
    PREVIEW_WIDTH = int(available_height * PREVIEW_ASPECT_RATIO)

PREVIEW_X = CONTROLS_WIDTH + (PANEL_X * 2)
PREVIEW_Y = (GUI_HEIGHT - PREVIEW_HEIGHT) // 2
COMPOSITION_WIDTH = 1920
COMPOSITION_HEIGHT = 1080

try:
    FONT_PATH = "arial.ttf"
    if not os.path.exists(FONT_PATH): FONT_PATH = pygame.font.get_default_font()
    FONT_SM = pygame.font.Font(FONT_PATH, 16)
    FONT_MD = pygame.font.Font(FONT_PATH, 20)
    PIL_FONT = ImageFont.truetype(FONT_PATH, 40)
except Exception:
    pygame.font.init()
    FONT_PATH = pygame.font.get_default_font()
    FONT_SM, FONT_MD, PIL_FONT = pygame.font.Font(None, 20), pygame.font.Font(None, 26), ImageFont.load_default()

COLOR_BG, COLOR_PANEL_BG, COLOR_TEXT = (40, 40, 40), (60, 60, 60), (230, 230, 230)
COLOR_ACCENT, COLOR_HOVER, COLOR_SUCCESS = (232, 90, 79), (100, 150, 255), (80, 170, 120)

tk_root = tk.Tk()
tk_root.withdraw()

class ImageAsset:
    def __init__(self, key, display_name, pos_percent, initial_size_comp, movable=True):
        self.key, self.display_name, self.movable = key, display_name, movable
        self.path, self.pil_img, self.preview_img = None, None, None
        self.x_percent, self.y_percent = pos_percent[0], pos_percent[1]
        self.size_w_comp = initial_size_comp
        self.rect_on_preview = pygame.Rect(0, 0, 0, 0)
        self.is_dragging, self.is_hovered = False, False

    def load_image(self, path):
        if not path or not os.path.exists(path): return
        self.path = path
        try:
            self.pil_img = Image.open(self.path).convert("RGBA")
            self.create_preview_surface()
        except Exception as e:
            print(f"Erro ao carregar {self.display_name}: {e}")
            self.path = None

    def create_preview_surface(self):
        if not self.pil_img:
            self.preview_img = None
            return
        scale_x = PREVIEW_WIDTH / COMPOSITION_WIDTH
        preview_w = int(self.size_w_comp * scale_x)
        aspect_ratio = self.pil_img.height / self.pil_img.width
        preview_h = int(preview_w * aspect_ratio)
        if preview_w < 1 or preview_h < 1: return
        img_copy = self.pil_img.copy()
        resized_img = img_copy.resize((preview_w, preview_h), Image.Resampling.LANCZOS)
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

        # --- LÓGICA DE LIMITE DE TAMANHO CORRIGIDA (Bug #3) ---
        min_size = 50
        
        # Calcula a proporção da imagem e da composição
        asset_aspect = self.pil_img.height / self.pil_img.width
        comp_aspect = COMPOSITION_HEIGHT / COMPOSITION_WIDTH

        # Determina o tamanho máximo baseado na dimensão limitante
        if asset_aspect > comp_aspect:
            # Imagem é mais "alta" que a composição, a altura é o limite
            max_h = COMPOSITION_HEIGHT
            max_w_comp = max_h / asset_aspect
        else:
            # Imagem é mais "larga", a largura é o limite
            max_w_comp = COMPOSITION_WIDTH

        # Aplica o fator de redimensionamento
        self.size_w_comp *= factor
        
        # Garante que o tamanho não ultrapasse os limites mínimo e máximo
        self.size_w_comp = max(min_size, min(self.size_w_comp, max_w_comp))
        
        self.create_preview_surface()

    def draw(self, surface):
        if not self.preview_img: return
        self.rect_on_preview.x = PREVIEW_X + int((self.x_percent / 100) * PREVIEW_WIDTH)
        self.rect_on_preview.y = PREVIEW_Y + int((self.y_percent / 100) * PREVIEW_HEIGHT)
        self.rect_on_preview.size = self.preview_img.get_size()
        surface.blit(self.preview_img, self.rect_on_preview)
        if self.is_dragging: pygame.draw.rect(surface, COLOR_ACCENT, self.rect_on_preview, 3)
        elif self.is_hovered and self.movable: pygame.draw.rect(surface, COLOR_HOVER, self.rect_on_preview, 2)

    def handle_mouse_event(self, event, mouse_pos):
        if not self.movable or not self.preview_img:
            self.is_hovered = False
            return False
        self.is_hovered = self.rect_on_preview.collidepoint(mouse_pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered:
            self.is_dragging = True
            return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.is_dragging = False
        if event.type == pygame.MOUSEMOTION and self.is_dragging:
            dx_percent = (event.rel[0] / PREVIEW_WIDTH) * 100
            dy_percent = (event.rel[1] / PREVIEW_HEIGHT) * 100
            self.x_percent += dx_percent
            self.y_percent += dy_percent
            self.clamp_position()
            return True
        return self.is_hovered

class FileSelector:
    def __init__(self, y_pos, label, asset):
        self.rect = pygame.Rect(PANEL_X, y_pos, CONTROLS_WIDTH, 40)
        self.thumb_rect = pygame.Rect(PANEL_X + (CONTROLS_WIDTH - 160) // 2, y_pos + 50, 160, 90)
        self.label, self.asset, self.button_text = label, asset, f"Selecionar {label}"
        self.color = (80, 80, 80)
    def select_file(self):
        file_path = None
        try:
            subprocess.run(["which", "zenity"], check=True, capture_output=True)
            result = subprocess.run(["zenity", "--file-selection", "--title=Selecione uma Imagem", "--file-filter=Imagens (png jpg) | *.png *.jpg", "--file-filter=Todos os arquivos | *"], capture_output=True, text=True, check=True)
            file_path = result.stdout.strip()
        except (subprocess.CalledProcessError, FileNotFoundError):
            try:
                subprocess.run(["which", "kdialog"], check=True, capture_output=True)
                result = subprocess.run(["kdialog", "--getopenfilename", "."], capture_output=True, text=True, check=True)
                file_path = result.stdout.strip()
            except (subprocess.CalledProcessError, FileNotFoundError):
                print("Zenity/KDialog não encontrado, usando Tkinter.")
                file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.png *.jpg"), ("All files", "*.*")])
        if file_path: self.asset.load_image(file_path)
    def draw(self, screen):
        pygame.draw.rect(screen, COLOR_SUCCESS if self.asset.path else self.color, self.rect, border_radius=5)
        text_surf = FONT_SM.render(self.button_text, True, COLOR_TEXT)
        screen.blit(text_surf, text_surf.get_rect(center=self.rect.center))
        pygame.draw.rect(screen, (30, 30, 30), self.thumb_rect)
        if self.asset.pil_img:
            thumb_pil = self.asset.pil_img.copy()
            thumb_pil.thumbnail(self.thumb_rect.size, Image.Resampling.LANCZOS)
            thumb_surf = pygame.image.fromstring(thumb_pil.tobytes(), thumb_pil.size, thumb_pil.mode).convert_alpha()
            screen.blit(thumb_surf, thumb_surf.get_rect(center=self.thumb_rect.center))
        else:
            placeholder_text = FONT_SM.render("Sem Imagem", True, (150, 150, 150))
            screen.blit(placeholder_text, placeholder_text.get_rect(center=self.thumb_rect.center))
        pygame.draw.rect(screen, (80, 80, 80), self.thumb_rect, 1, border_radius=3)
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos):
            self.select_file(); return True
        return False
class GenerateButton:
    def __init__(self, rect, text, action):
        self.rect, self.text, self.action = pygame.Rect(rect), text, action
    def draw(self, screen):
        pygame.draw.rect(screen, COLOR_ACCENT, self.rect, border_radius=8)
        text_surf = FONT_MD.render(self.text, True, COLOR_TEXT)
        screen.blit(text_surf, text_surf.get_rect(center=self.rect.center))
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos):
            self.action(); return True
        return False

def main():
    pygame.init()
    screen = pygame.display.set_mode((GUI_WIDTH, GUI_HEIGHT))
    pygame.display.set_caption("Game Image Composer V10")
    clock = pygame.time.Clock()

    assets = {
        'screenshot': ImageAsset('screenshot', "Screenshot", (0, 0), 1920, movable=False),
        'cover': ImageAsset('cover', "Capa", (10, 20), 450),
        'name': ImageAsset('name', "Nome", (35, 5), 800),
        'logo': ImageAsset('logo', "Logo", (88, 75), 150),
    }
    drawing_order = ['cover', 'name', 'logo']
    description_text = "Um texto de exemplo cativante!"
    gui_components, y_offset = [], PANEL_Y + 50
    for key in ['screenshot'] + drawing_order:
        gui_components.append(FileSelector(y_offset, assets[key].display_name, assets[key]))
        y_offset += 150

    def generate_image_action():
        print("Iniciando composição final...")
        final_canvas = Image.new('RGB', (COMPOSITION_WIDTH, COMPOSITION_HEIGHT), color='black')
        if assets['screenshot'].pil_img: final_canvas.paste(assets['screenshot'].pil_img.convert("RGB"), (0,0))
        for key in drawing_order:
            asset = assets[key]
            if not asset.pil_img: continue
            img_to_paste, comp_w = asset.pil_img.copy(), int(asset.size_w_comp)
            comp_h = int(comp_w * (img_to_paste.height / img_to_paste.width))
            img_to_paste = img_to_paste.resize((comp_w, comp_h), Image.Resampling.LANCZOS)
            pos_x, pos_y = int((asset.x_percent/100)*COMPOSITION_WIDTH), int((asset.y_percent/100)*COMPOSITION_HEIGHT)
            final_canvas.paste(img_to_paste, (pos_x, pos_y), img_to_paste)
        draw = ImageDraw.Draw(final_canvas, 'RGBA')
        desc_frame_y = COMPOSITION_HEIGHT - 200
        draw.rectangle([(0, desc_frame_y), (COMPOSITION_WIDTH, COMPOSITION_HEIGHT)], fill=(0,0,0,180))
        draw.text((50, desc_frame_y + 30), "★★★★☆ - RPG de Ação", font=PIL_FONT, fill='white')
        draw.text((50, desc_frame_y + 80), description_text, font=PIL_FONT, fill='white')
        save_path = filedialog.asksaveasfilename(defaultextension=".png", initialfile="game_composition_v10.png", filetypes=[("PNG files", "*.png")])
        if save_path:
            final_canvas.convert("RGB").save(save_path, "PNG")
            print(f"SUCESSO: Imagem salva em {save_path}")

    generate_button = GenerateButton((PANEL_X, GUI_HEIGHT - 80, CONTROLS_WIDTH, 60), "Gerar Imagem Final", generate_image_action)
    gui_components.append(generate_button)
    running, dragged_asset = True, None

    while running:
        mouse_pos, current_hovered_asset = pygame.mouse.get_pos(), None
        for key in reversed(drawing_order):
            if assets[key].handle_mouse_event(pygame.event.Event(pygame.USEREVENT), mouse_pos):
                current_hovered_asset = assets[key]; break
        for key, asset in assets.items():
            if asset is not current_hovered_asset: asset.is_hovered = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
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
            for component in gui_components:
                if component.handle_event(event): break
            else:
                if current_hovered_asset and current_hovered_asset.handle_mouse_event(event, mouse_pos) and current_hovered_asset.is_dragging:
                    dragged_asset = current_hovered_asset
        
        screen.fill(COLOR_BG)
        panel_rect = pygame.Rect(0, 0, CONTROLS_WIDTH + PANEL_X, GUI_HEIGHT)
        pygame.draw.rect(screen, COLOR_PANEL_BG, panel_rect)
        title_surf = FONT_MD.render("Controles de Composição", True, COLOR_TEXT)
        screen.blit(title_surf, title_surf.get_rect(center=(panel_rect.centerx, PANEL_Y + 15)))
        for component in gui_components: component.draw(screen)
        preview_bg_rect = pygame.Rect(PREVIEW_X, PREVIEW_Y, PREVIEW_WIDTH, PREVIEW_HEIGHT)
        if assets['screenshot'].preview_img:
            scaled_ss = pygame.transform.smoothscale(assets['screenshot'].preview_img, preview_bg_rect.size)
            screen.blit(scaled_ss, preview_bg_rect)
        else: pygame.draw.rect(screen, (20,20,20), preview_bg_rect)
        for key in drawing_order: assets[key].draw(screen)
        pygame.draw.rect(screen, (0,0,0), preview_bg_rect, 2)
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()

if __name__ == '__main__':
    main()
