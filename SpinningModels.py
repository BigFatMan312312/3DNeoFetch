import numpy as np
import time
import sys
import os
import platform
import subprocess
import random
import argparse 

# --- USER CONFIGURATION (Distro Paths and Scales) ---
DEBIAN_OBJ_PATH = os.path.join(os.getcwd(), "Models/Debian.obj")
ARCH_OBJ_PATH = os.path.join(os.getcwd(), "Models/ArchLogo.obj")

DEBIAN_SCALE = 0.8
ARCH_SCALE = 0.9

# --- ANSI Color Codes for Terminal ---
COLOR_CODES = [
    "\033[90m",  # 0: Dark Gray (Dim)
    "\033[34m",  # 1: Blue
    "\033[36m",  # 2: Cyan
    "\033[32m",  # 3: Green
    "\033[33m",  # 4: Yellow
    "\033[93m",  # 5: Bright Yellow
    "\033[31m",  # 6: Red
    "\033[91m",  # 7: Bright Red
    "\033[97m"   # 8+: White/Bright White
]
COLOR_RESET = "\033[0m"

# --- Configuration (Global Constants) ---
THETA_SPEED = -0.04    # Rotation speed
Z_OFFSET = 5.0         
K1 = 40.0              # Projection constant (screen size of object)
NEOFETCH_LINES = 11    # Space for system info (Header, Distro, Platform, Python, Kernel, CPU, GPU, Uptime, Renderer)
ASCII_CHARS = ".,-~:;=!*#$@" 
LIGHT_DIRECTION = np.array([0, 0, 1]) 

V = None 
F = None 

# ----------------------------------------------------------------------
## Helper Function 1: Distro Detection
# ----------------------------------------------------------------------
def detect_distro():
    """Detects the current Linux distribution using /etc/os-release."""
    try:
        with open("/etc/os-release", "r") as f:
            content = f.read()
            if "ID=debian" in content or "ID_LIKE=debian" in content:
                return "debian"
            if "ID=arch" in content or "ID_LIKE=arch" in content:
                return "arch"
    except FileNotFoundError:
        pass
    
    if platform.system() != 'Linux':
        return platform.system()
        
    return "unknown"

# ----------------------------------------------------------------------
## Helper Function 2: Custom System Info (Neofetch)
# ----------------------------------------------------------------------
def get_system_info(detected_distro):
    """Gathers custom system/contextual info for the AI environment."""
    info = []
    
    # Header
    username = os.environ.get('USER', 'user')
    hostname = os.environ.get('HOSTNAME', 'localhost')
    info.append(f"{COLOR_CODES[5]}{username}@{hostname}{COLOR_RESET}")
    info.append(f"{COLOR_CODES[8]}{'-' * (len(username) + len(hostname) + 1)}{COLOR_RESET}")

    # Distro/OS Info
    info.append(f"{COLOR_CODES[2]}Distro:{COLOR_RESET} {detected_distro.capitalize()}")
    
    # Environment Info
    info.append(f"{COLOR_CODES[3]}Platform:{COLOR_RESET} {platform.system()} / {platform.release()}")
    info.append(f"{COLOR_CODES[4]}Python:{COLOR_RESET} {platform.python_version()}")

    # Kernel Info
    try:
        kernel_version = subprocess.check_output("uname -r", shell=True, stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        kernel_version = "N/A (Virtual Environment)"
    info.append(f"{COLOR_CODES[1]}Kernel:{COLOR_RESET} {kernel_version}")

    # CPU Info 
    try:
        # Tries to read the CPU model name from /proc/cpuinfo (a common Linux file)
        cpu_model = subprocess.check_output("grep 'model name' /proc/cpuinfo | head -n 1 | cut -d: -f2", shell=True, stderr=subprocess.DEVNULL).decode().strip()
        cpu_info = cpu_model.strip() if cpu_model.strip() else "N/A (Could not read /proc/cpuinfo)"
    except Exception:
        # Fallback if the command fails entirely
        cpu_info = "Virtual/Emulated CPU"
    info.append(f"{COLOR_CODES[6]}CPU:{COLOR_RESET} {cpu_info}") 
    
    # GPU Info
    try:
        # Tries to find GPU using lspci
        gpu_model = subprocess.check_output("lspci -nnk | grep -i vga -A3 | grep 'VGA compatible controller' | cut -d: -f3", shell=True, stderr=subprocess.DEVNULL).decode().strip()
        gpu_info = gpu_model.strip() if gpu_model.strip() else "N/A (No GPU found via lspci)"
    except Exception:
        # Fallback if the command fails entirely
        gpu_info = "Virtual/Software Rendered"
    info.append(f"{COLOR_CODES[7]}GPU:{COLOR_RESET} {gpu_info}") 

    # AI/Model Info
    info.append(f"{COLOR_CODES[6]}Uptime:{COLOR_RESET} Continuous")
    info.append(f"{COLOR_CODES[7]}Renderer:{COLOR_RESET} ASCII/Python")
    

    return info
        
# ----------------------------------------------------------------------
## 3. OBJ Parser Function (Now accepts object_scale as an argument)
# ----------------------------------------------------------------------
def load_obj(filepath, object_scale):
    """Parses a simple Wavefront .obj file for vertices (v) and faces (f) and applies initial scaling."""
    vertices = []
    faces = []
    
    try:
        with open(filepath, 'r') as f:
            for line in f:
                parts = line.split()
                if not parts:
                    continue
                
                if parts[0] == 'v':
                    try:
                        # Apply object_scale directly to vertices as they are loaded
                        v_x = float(parts[1]) * object_scale
                        v_y = float(parts[2]) * object_scale
                        v_z = float(parts[3]) * object_scale
                        vertices.append([v_x, v_y, v_z])
                    except ValueError:
                        continue 

                elif parts[0] == 'f':
                    face_indices = []
                    for part in parts[1:]:
                        try:
                            # OBJ indices are 1-based, Python lists are 0-based
                            vertex_index = int(part.split('/')[0]) - 1 
                            face_indices.append(vertex_index)
                        except ValueError:
                             continue 
                    
                    # Convert N-gons to triangles (triangle fan)
                    if len(face_indices) >= 3:
                        for i in range(1, len(face_indices) - 1):
                            faces.append([face_indices[0], face_indices[i], face_indices[i+1]])

        if not vertices or not faces:
            raise ValueError(f"OBJ file {filepath} loaded no vertices or faces.")
            
        V_matrix = np.array(vertices, dtype=np.float32)
        F_matrix = np.array(faces, dtype=np.int32)
        print(f"Loaded {len(V_matrix)} vertices and {len(F_matrix)} faces with scale {object_scale}.")
        
        return V_matrix, F_matrix

    except FileNotFoundError:
        print(f"Error: OBJ file not found at {filepath}")
        return None, None
    except Exception as e:
        print(f"An error occurred during OBJ parsing: {e}")
        return None, None
        
# ----------------------------------------------------------------------
## 4. 3D Rotation Matrix Function (Unchanged)
# ----------------------------------------------------------------------
def create_rotation_matrix(angle_x, angle_y, angle_z):
    """Creates a combined 4x4 rotation matrix."""
    
    R_x = np.array([
        [1, 0, 0, 0],
        [0, np.cos(angle_x), -np.sin(angle_x), 0],
        [0, np.sin(angle_x), np.cos(angle_x), 0],
        [0, 0, 0, 1]
    ])
    
    R_y = np.array([
        [np.cos(angle_y), 0, np.sin(angle_y), 0],
        [0, 1, 0, 0],
        [-np.sin(angle_y), 0, np.cos(angle_y), 0],
        [0, 0, 0, 1]
    ])
    
    R_z = np.array([
        [np.cos(angle_z), -np.sin(angle_z), 0, 0],
        [np.sin(angle_z), np.cos(angle_z), 0, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1]
    ])
    
    return R_z @ R_y @ R_x

# ----------------------------------------------------------------------
## 5. Triangle Rasterization Function (Unchanged)
# ----------------------------------------------------------------------
def draw_triangle(p0, p1, p2, shade_index, screen, z_buffer, sw, sh):
    """Draws a filled triangle, incorporating color and Z-buffering."""
    
    color_code_index = min(len(COLOR_CODES) - 1, shade_index // (len(ASCII_CHARS) // len(COLOR_CODES)))
    color_code = COLOR_CODES[color_code_index]
    
    char_symbol = ASCII_CHARS[shade_index]
    colored_symbol = color_code + char_symbol + COLOR_RESET

    points = sorted([p0, p1, p2], key=lambda p: p[1])
    p0, p1, p2 = points[0], points[1], points[2]

    def interpolate(t, v1, v2):
        if v1[0] == v2[0]:
             return v1[1] if t <= v1[0] else v2[1]
        return v1[1] + (v2[1] - v1[1]) * (t - v1[0]) / (v2[0] - v1[0])


    for y in range(int(p0[1]), int(p2[1]) + 1):
        if not (0 <= y < sh):
            continue

        intersections = []
        
        # Intersection logic
        if p0[1] != p1[1] and p0[1] <= y <= p1[1]:
            x_val = interpolate(y, (p0[1], p0[0]), (p1[1], p1[0]))
            z_val = interpolate(y, (p0[1], p0[2]), (p1[1], p1[2]))
            intersections.append((x_val, z_val))
        
        if p0[1] != p2[1] and p0[1] <= y <= p2[1]:
            x_val = interpolate(y, (p0[1], p0[0]), (p2[1], p2[0]))
            z_val = interpolate(y, (p0[1], p0[2]), (p2[1], p2[2]))
            intersections.append((x_val, z_val))
        
        if p1[1] != p2[1] and p1[1] < y <= p2[1]:
            x_val = interpolate(y, (p1[1], p1[0]), (p2[1], p2[0]))
            z_val = interpolate(y, (p1[1], p1[2]), (p2[1], p2[2]))
            intersections.append((x_val, z_val))

        if len(intersections) >= 2:
            intersections.sort(key=lambda item: item[0])
            
            x_left, z_left = intersections[0]
            x_right, z_right = intersections[-1]
            
            for x in range(int(x_left), int(x_right) + 1):
                if not (0 <= x < sw):
                    continue
                
                if x_left != x_right:
                    t = (x - x_left) / (x_right - x_left)
                else:
                    t = 0.0
                    
                current_z = z_left + t * (z_right - z_left)
                
                if current_z > z_buffer[y, x]:
                    z_buffer[y, x] = current_z
                    screen[y][x] = colored_symbol


# ----------------------------------------------------------------------
## 6. Animation and Rendering Loop (Now accepts object_scale as an argument)
# ----------------------------------------------------------------------
def render_ascii_spin(V_data, F_data, current_distro, object_scale):
    """Main loop to render ASCII frames and print Neofetch info."""
    
    if V_data is None or F_data is None:
        print("Cannot render: No valid 3D data loaded.")
        return

    light_dir = LIGHT_DIRECTION / np.linalg.norm(LIGHT_DIRECTION)
    V_homogeneous = np.hstack([V_data, np.ones((len(V_data), 1))])
    
    theta = 0.0 # Animation rotation angle
    system_info = get_system_info(current_distro)
    
    # --- Initial Perspective Setup ---
    # Translate up by object_scale so the base sits flat at Y=0
    T_y = np.array([
        [1, 0, 0, 0],
        [0, 1, 0, object_scale],  
        [0, 0, 1, 0],
        [0, 0, 0, 1]
    ]).T
    
    # Initial tilt to view the top and side
    tilt_angle_x = np.pi / 12.0 
    tilt_angle_z = np.pi / 12.0 
    R_init = create_rotation_matrix(angle_x=tilt_angle_x, angle_y=0.0, angle_z=tilt_angle_z)
    
    V_transformed = V_homogeneous @ T_y @ R_init

    print("Starting 3D Neofetch animation (Press Ctrl+C to stop)...")
    
    while True:
        try:
            cols, lines = os.get_terminal_size()
            SCREEN_WIDTH = cols
            # Reserve space for the Neofetch output
            SCREEN_HEIGHT = lines - NEOFETCH_LINES - 1 
        except OSError:
            SCREEN_WIDTH = 80
            SCREEN_HEIGHT = 40 - NEOFETCH_LINES

        if SCREEN_HEIGHT < 10:
            sys.stdout.write('\033[H')
            print(f"Terminal height is too small to display object and Neofetch ({lines} rows).")
            time.sleep(1)
            continue
            
        sys.stdout.write('\033[H')
        
        # --- Animation Rotation ---
        R_anim = create_rotation_matrix(angle_x=0.0, angle_y=theta, angle_z=0.0)
        rotated_V = (V_transformed @ R_anim)[:, :3]

        screen = [[' ' for _ in range(SCREEN_WIDTH)] for _ in range(SCREEN_HEIGHT)]
        z_buffer = np.full((SCREEN_HEIGHT, SCREEN_WIDTH), -float('inf'))

        # Y_CENTER_OFFSET is relative to the *reduced* SCREEN_HEIGHT
        Y_CENTER_OFFSET = SCREEN_HEIGHT * 0.75 

        for face_indices in F_data:
            p0_3d, p1_3d, p2_3d = rotated_V[face_indices[0]], rotated_V[face_indices[1]], rotated_V[face_indices[2]]

            normal = np.cross(p2_3d - p0_3d, p1_3d - p0_3d)
            normal_length = np.linalg.norm(normal)
            if normal_length == 0: continue 
            normal = normal / normal_length 

            if np.dot(normal, light_dir) < 0: continue 

            # Projection
            ooz0, ooz1, ooz2 = 1 / (p0_3d[2] + Z_OFFSET), 1 / (p1_3d[2] + Z_OFFSET), 1 / (p2_3d[2] + Z_OFFSET)

            # Applying center offset
            p0_screen = (SCREEN_WIDTH / 2 + K1 * p0_3d[0] * ooz0, Y_CENTER_OFFSET - K1 * p0_3d[1] * ooz0, p0_3d[2])
            p1_screen = (SCREEN_WIDTH / 2 + K1 * p1_3d[0] * ooz1, Y_CENTER_OFFSET - K1 * p1_3d[1] * ooz1, p1_3d[2])
            p2_screen = (SCREEN_WIDTH / 2 + K1 * p2_3d[0] * ooz2, Y_CENTER_OFFSET - K1 * p2_3d[1] * ooz2, p2_3d[2])

            # Shading Calculation
            brightness = max(0.0, np.dot(normal, light_dir))
            shade_index = int(brightness * (len(ASCII_CHARS) - 1))
            shade_index = max(0, min(len(ASCII_CHARS) - 1, shade_index))

            draw_triangle(p0_screen, p1_screen, p2_screen, shade_index, screen, z_buffer, SCREEN_WIDTH, SCREEN_HEIGHT)

        frame_output = '\n'.join(''.join(row) for row in screen)
        sys.stdout.write(frame_output)
        
        # --- Print Neofetch Info at the bottom ---
        sys.stdout.write('\n' + COLOR_RESET + '-' * SCREEN_WIDTH + '\n')
        
        for i, line in enumerate(system_info):
            # Pad the line with spaces to fill the rest of the terminal width
            padding = max(0, SCREEN_WIDTH - len(line) - 1) 
            sys.stdout.write(line + ' ' * padding + '\n')
        
        sys.stdout.flush()

        theta += THETA_SPEED
        time.sleep(1/30) # ~30 FPS

# ----------------------------------------------------------------------
## 7. Main Execution (Distro Selection and File Loading with --force)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    
    # 0. Set up argument parsing for the --force flag
    parser = argparse.ArgumentParser(
        description="Render a spinning 3D OBJ as ASCII art based on detected Linux distribution.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument(
        '--force',
        type=str,
        default=None,  
        choices=['debian', 'arch'],
        help="Force the script to load a specific distro's model and scale for debugging (e.g., --force=debian)."
    )
    
    args = parser.parse_args()
    
    OBJ_FILE_TO_LOAD = None
    FINAL_OBJECT_SCALE = None
    
    # 1. Determine the target distro
    if args.force:
        current_distro_id = args.force
        print(f"FORCING load mode: {current_distro_id.capitalize()}")
    else:
        current_distro_id = detect_distro()

    # 2. Determine file and scale based on target distro
    if current_distro_id == "debian":
        OBJ_FILE_TO_LOAD = DEBIAN_OBJ_PATH
        FINAL_OBJECT_SCALE = DEBIAN_SCALE
        final_distro_name = "Debian"
    elif current_distro_id == "arch":
        OBJ_FILE_TO_LOAD = ARCH_OBJ_PATH
        FINAL_OBJECT_SCALE = ARCH_SCALE
        final_distro_name = "Arch"
    else:
        # 3. Default (Randomly pick one if unknown/non-Linux and not forced)
        random_choice = random.choice(["debian", "arch"])
        if random_choice == "debian":
            OBJ_FILE_TO_LOAD = DEBIAN_OBJ_PATH
            FINAL_OBJECT_SCALE = DEBIAN_SCALE
            final_distro_name = f"{current_distro_id.capitalize()} (Default: Debian)"
        else:
            OBJ_FILE_TO_LOAD = ARCH_OBJ_PATH
            FINAL_OBJECT_SCALE = ARCH_SCALE
            final_distro_name = f"{current_distro_id.capitalize()} (Default: Arch)"
        
    # FINAL_OBJECT_SCALE is now a local variable used directly
    print(f"Target System: {final_distro_name}. Loading {OBJ_FILE_TO_LOAD} with scale {FINAL_OBJECT_SCALE}.")

    # 4. Generate placeholder files if they don't exist
    if not os.path.exists(DEBIAN_OBJ_PATH):
        os.makedirs(os.path.dirname(DEBIAN_OBJ_PATH), exist_ok=True)
        print(f"Creating placeholder cube file at: {DEBIAN_OBJ_PATH}")
        cube_obj_data = """
# Debian Cube (Default placeholder)
v -1.0 -1.0 -1.0
v 1.0 -1.0 -1.0
v 1.0 1.0 -1.0
v -1.0 1.0 -1.0
v -1.0 -1.0 1.0
v 1.0 -1.0 1.0
v 1.0 1.0 1.0
v -1.0 1.0 1.0

f 1 2 3 4
f 8 7 6 5
f 4 3 7 8
f 5 6 2 1
f 5 1 4 8
f 2 6 7 3
"""
        with open(DEBIAN_OBJ_PATH, 'w') as f:
            f.write(cube_obj_data)
        
    if not os.path.exists(ARCH_OBJ_PATH):
        os.makedirs(os.path.dirname(ARCH_OBJ_PATH), exist_ok=True)
        print(f"Creating placeholder cone file at: {ARCH_OBJ_PATH}")
        cone_obj_data = """
# Arch Cone (Default placeholder)
v 0.0 2.0 0.0
v 1.0 0.0 0.0
v 0.5 0.0 0.866
v -0.5 0.0 0.866
v -1.0 0.0 0.0
v -0.5 0.0 -0.866
v 0.5 0.0 -0.866

# Cone side faces (triangles meeting at apex 1)
f 1 2 3
f 1 3 4
f 1 4 5
f 1 5 6
f 1 6 7
f 1 7 2

# Base face (hexagon converted to triangles)
f 2 7 6
f 2 6 5
f 2 5 4
f 2 4 3
"""
        with open(ARCH_OBJ_PATH, 'w') as f:
            f.write(cone_obj_data)

    # 5. Load the determined OBJ file, passing the scale
    V, F = load_obj(OBJ_FILE_TO_LOAD, FINAL_OBJECT_SCALE)

    try:
        # 6. Render, passing the scale
        render_ascii_spin(V, F, final_distro_name, FINAL_OBJECT_SCALE)
    except KeyboardInterrupt:
        sys.stdout.write('\033[H\033[J')
        print(COLOR_RESET + "Animation stopped.")
    except Exception as e:
        sys.stdout.write('\033[H\033[J')
        print(COLOR_RESET + f"An unexpected error occurred: {e}")