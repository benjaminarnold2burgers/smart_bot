import os
import sys
import subprocess

def main():
    # Path to the monitor app
    monitor_script = os.path.join("web", "monitor_app.py")
    
    if not os.path.exists(monitor_script):
        print(f"Error: Could not find {monitor_script}")
        return

    print(f"Starting Monitor App ({monitor_script})...")
    print("Open http://localhost:5002 in your browser.")
    
    try:
        # Run the monitor app using the current python executable
        subprocess.run([sys.executable, monitor_script])
    except KeyboardInterrupt:
        print("\nMonitor stopped.")
    except Exception as e:
        print(f"Error running monitor: {e}")

if __name__ == "__main__":
    main()
