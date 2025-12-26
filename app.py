# -*- coding: utf-8 -*-
"""
Editor de Template para Composição de Imagens de Jogos
Versão Final (v10): app_final_v10.py

Últimos ajustes:
- Reestrutura o loop de eventos de forma explícita para resolver de vez
  o bug do clique duplo (em salvar e carregar).
- Mantém todas as outras funcionalidades.
"""

# 1. Imports Organizados
import json
import os
import subprocess
from shutil import which
import pygame
import tkinter as tk
from tkinter import filedialog
from PIL import Image, ImageDraw, ImageFont

# --- 2. Configurações Globais e Constantes ---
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
TEMPLATE_DIR = "templates/"

try:
    FONT_PATH = "arial.ttf"
    if not os.path.exists(FONT_PATH): FONT_PATH = pygame.font.get_default_font()
    FONT_SM, FONT_MD = pygame.font.Font(FONT_PATH, 16), pygame.font.Font(FONT_PATH, 20)
    PIL_FONT = ImageFont.truetype(FONT_PATH, 40)
except Exception:
    pygame.font.init()
    FONT_PATH, FONT_SM, FONT_MD, PIL_FONT = pygame.font.get_default_font(), pygame.font.Font(None, 20), pygame.font.Font(None, 26), ImageFont.load_default()

COLOR_BG, COLOR_PANEL_BG, COLOR_TEXT = (40,40,40), (60,60,60), (230,230,230)
COLOR_ACCENT, COLOR_HOVER, COLOR_SUCCESS = (232,90,79), (100,150,255), (80,170,120)

tk_root = tk.Tk()
tk_root.withdraw()

# --- 3. Classes Principais (sem modificações) ---
class ImageAsset:
    def __init__(self, key, display_name, pos_percent, initial_size_comp, movable=True):
        self.key, self.display_name, self.movable = key, display_name, movable
        self.path, self.pil_img, self.preview_img, self.thumbnail_surf = None, None, None, None
        self.fixed_preview_scaled_surf = None
        self.x_percent, self.y_percent = pos_percent[0], pos_percent[1]
        self.size_w_comp = initial_size_comp
        self.rect_on_preview = pygame.Rect(0, 0, 0, 0)
        self.is_dragging, self.is_hovered = False, False
    def load_image(self, path, thumb_size=(160, 90)):
        if not path or not os.path.exists(path): self.path, self.pil_img, self.preview_img, self.thumbnail_surf, self.fixed_preview_scaled_surf = None, None, None, None, None; return
        self.path = path
        try:
            self.pil_img = Image.open(self.path).convert("RGBA"); self.create_preview_surface()
            thumb_pil = self.pil_img.copy(); thumb_pil.thumbnail(thumb_size, Image.Resampling.LANCZOS)
            self.thumbnail_surf = pygame.image.fromstring(thumb_pil.tobytes(), thumb_pil.size, thumb_pil.mode).convert_alpha()
        except Exception as e: print(f"Erro ao carregar '{self.display_name}': {e}"); self.path = None
    def create_preview_surface(self):
        if not self.pil_img: self.preview_img, self.fixed_preview_scaled_surf = None, None; return
        scale_x = PREVIEW_WIDTH / COMPOSITION_WIDTH
        preview_w, aspect_ratio = int(self.size_w_comp * scale_x), self.pil_img.height / self.pil_img.width
        preview_h = int(preview_w * aspect_ratio)
        if preview_w < 1 or preview_h < 1: return
        resized_img = self.pil_img.copy().resize((preview_w, preview_h), Image.Resampling.LANCZOS)
        self.preview_img = pygame.image.fromstring(resized_img.tobytes(), resized_img.size, resized_img.mode).convert_alpha()
        if not self.movable: self.fixed_preview_scaled_surf = pygame.transform.smoothscale(self.preview_img, (PREVIEW_WIDTH, PREVIEW_HEIGHT))
        self.clamp_position()
    def clamp_position(self):
        if not self.preview_img: return
        width_percent = (self.preview_img.get_width()/PREVIEW_WIDTH)*100
        height_percent = (self.preview_img.get_height()/PREVIEW_HEIGHT)*100
        self.x_percent = max(0, min(self.x_percent, 100-width_percent)); self.y_percent = max(0, min(self.y_percent, 100-height_percent))
    def update_size(self, factor):
        if not self.movable or not self.pil_img: return
        min_size, asset_aspect = 50, self.pil_img.height / self.pil_img.width
        comp_aspect = COMPOSITION_HEIGHT / COMPOSITION_WIDTH
        max_w_comp = (COMPOSITION_HEIGHT / asset_aspect) if asset_aspect > comp_aspect else COMPOSITION_WIDTH
        self.size_w_comp = max(min_size, min(self.size_w_comp * factor, max_w_comp)); self.create_preview_surface()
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

class FileSelector:
    def __init__(self, y_pos, label, asset):
        self.rect = pygame.Rect(PANEL_X, y_pos, CONTROLS_WIDTH, 30)
        self.thumb_rect = pygame.Rect(PANEL_X+(CONTROLS_WIDTH-160)//2, y_pos+35, 160, 90)
        self.label, self.asset, self.button_text, self.color = label, asset, f"Selecionar {label}", (80,80,80)
    def select_file(self):
        file_path = None; current_dir = os.getcwd()
        if which("zenity"):
            result = subprocess.run(["zenity","--file-selection",f"--title=Selecione {self.label}","--file-filter=Imagens | *.png *.jpg","--file-filter=Todos | *",f"--filename={current_dir}/"], capture_output=True, text=True)
            if result.returncode == 0: file_path = result.stdout.strip()
        elif which("kdialog"):
            result = subprocess.run(["kdialog","--getopenfilename", f"{current_dir}/", "Image files (*.png *.jpg)|All files (*)"], capture_output=True, text=True)
            if result.returncode == 0: file_path = result.stdout.strip()
        else: file_path = filedialog.askopenfilename(title=f"Selecione {self.label}", initialdir=current_dir, filetypes=[("Imagens", "*.png *.jpg"), ("Todos os arquivos", "*.*")])
        if file_path: self.asset.load_image(file_path, self.thumb_rect.size)
    def draw(self, screen):
        pygame.draw.rect(screen, COLOR_SUCCESS if self.asset.path else self.color, self.rect, border_radius=5)
        text_surf = FONT_SM.render(self.button_text, True, COLOR_TEXT); screen.blit(text_surf, text_surf.get_rect(center=self.rect.center))
        pygame.draw.rect(screen, (30,30,30), self.thumb_rect)
        if self.asset.thumbnail_surf: screen.blit(self.asset.thumbnail_surf, self.asset.thumbnail_surf.get_rect(center=self.thumb_rect.center))
        pygame.draw.rect(screen, (80,80,80), self.thumb_rect, 1, border_radius=3)
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos):
            self.select_file()
            return True
        return False

class Button:
    def __init__(self, rect, text, action, color=COLOR_ACCENT):
        self.rect, self.text, self.action, self.color = pygame.Rect(rect), text, action, color
    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect, border_radius=8)
        text_surf = FONT_MD.render(self.text, True, COLOR_TEXT); screen.blit(text_surf, text_surf.get_rect(center=self.rect.center))
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos):
            self.action()
            return True
        return False

def main():
    pygame.init()
    screen = pygame.display.set_mode((GUI_WIDTH, GUI_HEIGHT))
    pygame.display.set_caption("Editor de Template de Imagens (Versão Final)")
    clock = pygame.time.Clock()

    if not os.path.exists(TEMPLATE_DIR):
        os.makedirs(TEMPLATE_DIR); print(f"Pasta '{TEMPLATE_DIR}' criada.")

    assets = {
        'screenshot': ImageAsset('screenshot',"Screenshot",(0,0),1920,movable=False),
        'cover': ImageAsset('cover',"Capa",(10,20),450), 'name': ImageAsset('name',"Nome",(35,5),800),
        'logo': ImageAsset('logo',"Logo",(88,75),150),
    }
    drawing_order = ['cover', 'name', 'logo']
    gui_components, y_offset = [], PANEL_Y + 40
    for key in ['screenshot'] + drawing_order:
        gui_components.append(FileSelector(y_offset, assets[key].display_name, assets[key])); y_offset += 130

    def save_template_action():
        template_data = {"drawing_order": drawing_order, "assets": {}}
        for key, asset in assets.items():
            template_data["assets"][key] = {"path":asset.path, "x_percent":asset.x_percent, "y_percent":asset.y_percent, "size_w_comp":asset.size_w_comp}
        save_path = None
        if which("zenity"):
            result = subprocess.run(["zenity","--file-selection","--save","--confirm-overwrite",f"--title=Salvar Template","--file-filter=JSON | *.json",f"--filename={os.path.join(TEMPLATE_DIR, 'template.json')}"], capture_output=True, text=True)
            if result.returncode == 0: save_path = result.stdout.strip()
        elif which("kdialog"):
            result = subprocess.run(["kdialog","--getsavefilename",os.path.join(TEMPLATE_DIR, "template.json"),"JSON files (*.json)|All files (*)"], capture_output=True, text=True)
            if result.returncode == 0: save_path = result.stdout.strip()
        else: save_path = filedialog.asksaveasfilename(defaultextension=".json",initialfile="template.json",initialdir=TEMPLATE_DIR,filetypes=[("JSON files", "*.json")])
        if save_path:
            with open(save_path, 'w', encoding='utf-8') as f: json.dump(template_data, f, ensure_ascii=False, indent=4)
            print(f"SUCESSO: Template salvo em {save_path}")

    def load_template_action():
        nonlocal drawing_order
        load_path = None
        if which("zenity"):
            result = subprocess.run(["zenity","--file-selection",f"--title=Carregar Template","--file-filter=JSON | *.json", "--file-filter=Todos | *",f"--filename={TEMPLATE_DIR}"], capture_output=True, text=True)
            if result.returncode == 0: load_path = result.stdout.strip()
        elif which("kdialog"):
            result = subprocess.run(["kdialog","--getopenfilename", TEMPLATE_DIR, "JSON files (*.json)|All files (*)"], capture_output=True, text=True)
            if result.returncode == 0: load_path = result.stdout.strip()
        else: load_path = filedialog.askopenfilename(initialdir=TEMPLATE_DIR, filetypes=[("JSON files", "*.json")])
        if not load_path: return
        try:
            with open(load_path, 'r', encoding='utf-8') as f: template_data = json.load(f)
            drawing_order = template_data.get("drawing_order", drawing_order)
            for key, asset_data in template_data.get("assets", {}).items():
                if key in assets:
                    asset = assets[key]
                    asset.x_percent,asset.y_percent = asset_data.get("x_percent",asset.x_percent), asset_data.get("y_percent",asset.y_percent)
                    asset.size_w_comp = asset_data.get("size_w_comp", asset.size_w_comp)
                    asset.load_image(asset_data.get("path"))
            print(f"Template '{load_path}' carregado com sucesso.")
        except Exception as e: print(f"ERRO ao carregar template: {e}")

    button_h = 40
    save_button = Button((PANEL_X, GUI_HEIGHT-button_h-PANEL_Y, CONTROLS_WIDTH//2-5, button_h), "Salvar JSON", save_template_action, COLOR_SUCCESS)
    load_button = Button((PANEL_X+CONTROLS_WIDTH//2+5, GUI_HEIGHT-button_h-PANEL_Y, CONTROLS_WIDTH//2-5, button_h), "Carregar JSON", load_template_action)
    gui_components.extend([save_button, load_button])

    running, dragged_asset = True, None
    last_esc_press = 0
    
    # --- LOOP DE EVENTOS REATORADO E CORRIGIDO ---
    while running:
        mouse_pos = pygame.mouse.get_pos()
        current_hovered_asset = next((assets[key] for key in reversed(drawing_order) if assets[key].handle_mouse_event(pygame.event.Event(pygame.USEREVENT, {}), mouse_pos)), None)
        for asset in assets.values():
            if asset is not current_hovered_asset: asset.is_hovered = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            
            # --- Tratamento de Teclado ---
            if event.type == pygame.KEYDOWN:
                # Lógica do Double Esc
                if event.key == pygame.K_ESCAPE:
                    current_time = pygame.time.get_ticks()
                    if current_time - last_esc_press < 500: # 500 ms
                        running = False
                        break
                    last_esc_press = current_time
                # Lógica de Edição de Assets
                elif current_hovered_asset:
                    mods = pygame.key.get_mods()
                    if mods & pygame.KMOD_CTRL:
                        if event.key in (pygame.K_PLUS, pygame.K_EQUALS): current_hovered_asset.update_size(1.1)
                        elif event.key == pygame.K_MINUS: current_hovered_asset.update_size(0.9)
                    elif event.key == pygame.K_PAGEUP:
                        idx = drawing_order.index(current_hovered_asset.key)
                        if idx < len(drawing_order)-1: drawing_order[idx], drawing_order[idx+1] = drawing_order[idx+1], drawing_order[idx]
                    elif event.key == pygame.K_PAGEDOWN:
                        idx = drawing_order.index(current_hovered_asset.key)
                        if idx > 0: drawing_order[idx], drawing_order[idx-1] = drawing_order[idx-1], drawing_order[idx]
                continue # Evento de teclado consumido

            # --- Tratamento de Clique de Mouse ---
            if event.type == pygame.MOUSEBUTTONDOWN:
                # Primeiro, checa a UI. Se um botão for clicado, o evento é consumido.
                handled_by_ui = False
                for comp in gui_components:
                    if comp.handle_event(event):
                        handled_by_ui = True
                        break
                if handled_by_ui: continue

                # Se não foi na UI, checa se foi em um asset para iniciar o arraste.
                if current_hovered_asset and current_hovered_asset.handle_mouse_event(event, mouse_pos):
                    dragged_asset = current_hovered_asset
                continue

            # --- Outros eventos de Mouse ---
            if event.type == pygame.MOUSEMOTION:
                if dragged_asset: dragged_asset.handle_mouse_event(event, mouse_pos)
                continue

            if event.type == pygame.MOUSEBUTTONUP:
                if dragged_asset:
                    dragged_asset.handle_mouse_event(event, mouse_pos)
                    dragged_asset = None
                continue
        
        # --- Desenho da Tela ---
        screen.fill(COLOR_BG)
        panel_rect = pygame.Rect(0,0,CONTROLS_WIDTH+PANEL_X,GUI_HEIGHT)
        pygame.draw.rect(screen, COLOR_PANEL_BG, panel_rect)
        title_surf = FONT_MD.render("Editor de Template", True, COLOR_TEXT); screen.blit(title_surf, title_surf.get_rect(center=(panel_rect.centerx, PANEL_Y+15)))
        for component in gui_components: component.draw(screen)
        
        preview_bg_rect = pygame.Rect(PREVIEW_X, PREVIEW_Y, PREVIEW_WIDTH, PREVIEW_HEIGHT)
        if assets['screenshot'].fixed_preview_scaled_surf:
            screen.blit(assets['screenshot'].fixed_preview_scaled_surf, preview_bg_rect)
        else: pygame.draw.rect(screen, (20,20,20), preview_bg_rect)
        for key in drawing_order: assets[key].draw(screen)
        pygame.draw.rect(screen, (0,0,0), preview_bg_rect, 2)
        pygame.display.flip()
        clock.tick(60)
        
    pygame.quit()

if __name__ == '__main__':
    main()
