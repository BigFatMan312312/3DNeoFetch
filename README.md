# 3DNeoFetch
 3DNeoFetch: Spinning ASCII Art System Renderer

🚀 Overview

3DNeoFetch is a stylized system information tool written in Python that renders a spinning 3D model of your Linux distribution's logo (or a placeholder) using ASCII art and ANSI colors. It displays basic system information, similar to popular tools like neofetch, alongside the animated 3D object.

This script leverages the numpy library for 3D matrix transformations and terminal control codes to create a real-time, aesthetically pleasing animation right in your shell.

✨ Features

Real-time 3D Animation: Renders Wavefront .obj files into colored ASCII art, simulating 3D rotation and dynamic shading.

Distribution Detection: Automatically detects Debian or Arch Linux environments and loads the corresponding .obj file and scaling factor.

Custom System Info: Displays standard system details, including CPU, GPU (attempted), Kernel, Python version, and more.

Placeholder Objects: If the specified .obj files are missing, the script automatically generates basic placeholder shapes (a cube for Debian, a cone for Arch) to ensure continuous operation.

Force Mode: Allows you to override the auto-detection feature and explicitly choose a model using the --force flag.

⚙️ Prerequisites

You must have Python 3 and the NumPy library installed.

Install Python (if needed): Most modern Linux distributions have Python 3 pre-installed.

Install NumPy: Use pip (or pip3) to install the required library:

pip install numpy


📝 Setup

1. Save the Script

Save the provided Python code as a file named 3d_neofetch.py.

2. Configure File Paths (Optional)

If you have custom .obj models for the logos, modify the DEBIAN_OBJ_PATH and ARCH_OBJ_PATH variables at the top of the script to point to their locations. If you leave these paths as-is, the script will create simple placeholder files when first run.

# --- USER CONFIGURATION (Distro Paths and Scales) ---
DEBIAN_OBJ_PATH = "Models/Debian.obj"
ARCH_OBJ_PATH = "Models/ArchLogo.obj"
# ...


▶️ Usage

1. Basic Run (Auto-Detection)

Run the script directly. It will attempt to detect your Linux distribution and load the appropriate model and scale.

python 3d_neofetch.py


2. Force a Specific Model

Use the --force flag to explicitly load a model, overriding auto-detection or testing placeholders.

To force the Debian model and scale:

python 3d_neofetch.py --force=debian


To force the Arch model and scale:

python 3d_neofetch.py --force=arch


🛑 Stopping the Script

The script runs in a continuous loop to provide a real-time animation. To stop it, simply press:

Ctrl + C