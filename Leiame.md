# Editor de Template de Imagens para Jogos (Versão 1.0)

Este projeto é uma ferramenta com interface gráfica desenvolvida em Python para criar e editar templates de composição de imagens. O objetivo principal é facilitar a criação de um layout mestre que pode ser salvo como um arquivo JSON. Este arquivo JSON pode então ser usado por um script de automação separado para gerar imagens em lote, trocando dinamicamente os assets (imagens de fundo, ícones, etc.).

## Funcionalidades

- **Editor Visual:** Interface gráfica que permite a manipulação visual dos elementos.
- **Pré-visualização em Tempo Real:** Veja suas edições refletidas instantaneamente na área de pré-visualização de alta qualidade.
- **Manipulação de Assets:**
    - **Arrastar e Soltar:** Mova os elementos livremente pela tela.
    - **Redimensionamento:** Aumente ou diminua o tamanho dos elementos com `CTRL +` e `CTRL -`. O tamanho é limitado às bordas da tela.
    - **Ordenação de Camadas (Eixo Z):** Altere a profundidade dos elementos com `Page Up` e `Page Down`.
- **Salvar/Carregar Templates:**
    - Salve todo o layout (posições, tamanhos, caminhos de imagem e ordem das camadas) em um arquivo `.json`.
    - Carregue um arquivo `.json` para continuar editando um template.
    - A pasta `templates/` é criada automaticamente para organizar seus arquivos.
- **Interface Otimizada:**
    - Utiliza `zenity` ou `kdialog` (se instalados) para uma melhor experiência com as caixas de diálogo de seleção de arquivos.
    - Otimizado para evitar alto consumo de memória e processamento.
    - Atalho de "double Esc" para sair rapidamente do programa.

## Instalação

Recomenda-se o uso de um ambiente virtual (`venv`) para instalar as dependências.

1.  **Clone ou baixe o projeto e navegue até a pasta.**

2.  **Crie um ambiente virtual:**
    ```bash
    python -m venv .venv
    ```

3.  **Ative o ambiente virtual:**
    - No Linux ou macOS:
      ```bash
      source .venv/bin/activate
      ```
    - No Windows:
      ```bash
      .venv\Scripts\activate
      ```

4.  **Instale as dependências:**
    ```bash
    pip install -r requirements.txt
    ```
    *(Opcional)* Para uma melhor experiência com as caixas de diálogo no Linux, instale o `zenity`:
    ```bash
    # Para Debian/Ubuntu
    sudo apt-get install zenity
    # Para Fedora/CentOS
    sudo dnf install zenity
    ```

## Como Usar

1.  **Execute o aplicativo:**
    ```bash
    python app.py
    ```

2.  **Use a interface:**
    - **Painel de Controle (Esquerda):**
        - Clique nos botões **"Selecionar..."** para carregar as imagens para cada camada (Screenshot, Capa, Nome, Logo).
        - Use os botões **"Salvar JSON"** e **"Carregar JSON"** na parte inferior para gerenciar seus templates.
    - **Área de Pré-visualização (Direita):**
        - Clique e arraste um elemento para movê-lo.
        - Passe o mouse sobre um elemento e use `CTRL +` ou `CTRL -` para redimensioná-lo.
        - Passe o mouse sobre um elemento e use `Page Up` ou `Page Down` para alterar sua ordem na composição.

3.  **Para sair,** pressione a tecla `Esc` duas vezes rapidamente ou feche a janela.
