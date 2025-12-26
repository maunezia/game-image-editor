# Game Image Template Editor (Version 1.0)

This project is a GUI tool developed in Python to create and edit image composition templates. The main purpose is to facilitate the creation of a master layout that can be saved as a JSON file. This JSON file can then be used by a separate automation script to generate images in batches, dynamically swapping assets (background images, icons, etc.).

## Features

- **Visual Editor:** A graphical interface that allows for the visual manipulation of elements.
- **Real-Time Preview:** See your edits reflected instantly in the high-quality preview area.
- **Asset Manipulation:**
    - **Drag and Drop:** Freely move elements around the screen.
    - **Resizing:** Increase or decrease the size of elements with `Ctrl +` and `Ctrl -`. The size is constrained to the screen boundaries.
    - **Layer Ordering (Z-Axis):** Change the depth of elements with `Page Up` and `Page Down`.
- **Save/Load Templates:**
    - Save the entire layout (positions, sizes, image paths, and layer order) to a `.json` file.
    - Load a `.json` file to continue editing a template.
    - The `templates/` folder is automatically created to organize your files.
- **Optimized Interface:**
    - Uses `zenity` or `kdialog` (if installed on Linux) for a better file dialog experience.
    - Optimized to prevent high memory and CPU usage.
    - "Double Esc" shortcut to quickly exit the program.

## Installation

It is recommended to use a virtual environment (`venv`) to install the dependencies.

1.  **Clone or download the project and navigate to the folder.**

2.  **Create a virtual environment:**
    ```bash
    python -m venv .venv
    ```

3.  **Activate the virtual environment:**
    - On Linux or macOS:
      ```bash
      source .venv/bin/activate
      ```
    - On Windows:
      ```bash
      .venv\Scripts\activate
      ```

4.  **Install the dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
    *(Optional)* For a better file dialog experience on Linux, install `zenity`:
    ```bash
    # For Debian/Ubuntu
    sudo apt-get install zenity
    # For Fedora/CentOS
    sudo dnf install zenity
    ```

## How to Use

1.  **Run the application:**
    ```bash
    python app.py
    ```

2.  **Use the interface:**
    - **Control Panel (Left):**
        - Click the **"Selecionar..."** ("Select...") buttons to load images for each layer (Screenshot, Cover, Name, Logo).
        - Use the **"Salvar JSON"** ("Save JSON") and **"Carregar JSON"** ("Load JSON") buttons at the bottom to manage your templates.
    - **Preview Area (Right):**
        - Click and drag an element to move it.
        - Hover over an element and use `Ctrl +` or `Ctrl -` to resize it.
        - Hover over an element and use `Page Up` or `Page Down` to change its order in the composition.

3.  **To exit,** press the `Esc` key twice quickly or close the window.
