#!/bin/bash
#
# Script de Instalação para o Editor de Template de Imagens
#
# Este script automatiza o download, configuração do ambiente e instalação
# do aplicativo
#

# Saia imediatamente se um comando falhar
set -e

# --- Variáveis de Configuração (IMPORTANTE: Altere o GITHUB_USER) ---
GITHUB_USER="maunezia" # <--- MUDE AQUI para o seu nome de usuário do GitHub
REPO_NAME="game-image-editor"
INSTALL_DIR="$HOME/.local/share/$REPO_NAME"
BIN_DIR="$HOME/.local/bin"
LAUNCHER_NAME="game-image-editor"

# --- Funções Auxiliares ---
echo_color() {
    local color_code=$1
    shift
    echo -e "\033[${color_code}m$@\033[0m"
}

# --- Início da Instalação ---

echo_color "1;34" "Iniciando a instalação do Editor de Template de Imagens..."

# 1. Verificar dependências
echo_color "36" "Verificando dependências (git, python3, pip)..."
command -v git >/dev/null 2>&1 || { echo_color "1;31" "ERRO: git não está instalado. Por favor, instale-o e tente novamente."; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo_color "1;31" "ERRO: python3 não está instalado. Por favor, instale-o e tente novamente."; exit 1; }
command -v pip3 >/dev/null 2>&1 || { echo_color "1;31" "ERRO: pip3 não está instalado. Por favor, instale o python3-pip e tente novamente."; exit 1; }
echo_color "32" "Dependências encontradas."

# 2. Clonar o repositório
REPO_URL="https://github.com/${GITHUB_USER}/${REPO_NAME}.git"
if [ -d "$INSTALL_DIR" ]; then
    echo_color "33" "Diretório de instalação já existe em $INSTALL_DIR. Atualizando o repositório..."
    cd "$INSTALL_DIR"
    git pull origin main || { echo_color "1;31" "Falha ao atualizar o repositório."; exit 1; }
else
    echo_color "36" "Clonando o repositório de $REPO_URL..."
    git clone "$REPO_URL" "$INSTALL_DIR" || { echo_color "1;31" "Falha ao clonar o repositório. Verifique se o usuário e o nome do repositório estão corretos."; exit 1; }
    cd "$INSTALL_DIR"
fi

# 3. Configurar Ambiente Virtual
VENV_DIR=".venv"
if [ ! -d "$VENV_DIR" ]; then
    echo_color "36" "Criando ambiente virtual Python..."
    python3 -m venv "$VENV_DIR"
fi

echo_color "36" "Instalando dependências do projeto (pygame, Pillow)..."
"$VENV_DIR/bin/pip" install -r requirements.txt

# 4. Criar o script lançador
echo_color "36" "Configurando o comando de atalho '$LAUNCHER_NAME'..."
mkdir -p "$BIN_DIR"

# Conteúdo do script lançador
LAUNCHER_SCRIPT="#!/bin/bash
# Lançador para o Editor de Template de Imagens
cd \"$INSTALL_DIR\"
\"$INSTALL_DIR/$VENV_DIR/bin/python\" app.py
"
echo "$LAUNCHER_SCRIPT" > "$BIN_DIR/$LAUNCHER_NAME"
chmod +x "$BIN_DIR/$LAUNCHER_NAME"

# 5. Conclusão e Instruções Finais
echo_color "1;32" "Instalação concluída com sucesso!"
echo ""
echo_color "33" "IMPORTANTE:"
if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
    echo_color "1;33" "Seu diretório '$BIN_DIR' não parece estar no seu PATH."
    echo_color "1;33" "Para usar o comando '$LAUNCHER_NAME' de qualquer lugar, adicione a seguinte linha ao seu arquivo ~/.bashrc ou ~/.zshrc:"
    echo ""
    echo_color "37" "  export PATH=\"$HOME/.local/bin:$PATH\""
    echo ""
    echo_color "1;33" "Depois de adicionar, reinicie seu terminal ou rode 'source ~/.bashrc' (ou ~/.zshrc)."
    echo ""
    echo_color "32" "Por enquanto, você pode iniciar o programa com o comando completo:"
    echo_color "37" "  $BIN_DIR/$LAUNCHER_NAME"
else
    echo_color "1;32" "Agora você pode iniciar o programa de qualquer lugar no seu terminal apenas digitando:"
    echo_color "37" "  $LAUNCHER_NAME"
fi
echo ""
