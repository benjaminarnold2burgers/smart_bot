# Smart Bot: AI for Super Mario Bros.

## Project Overview

This project implements a Deep Reinforcement Learning agent to learn and play the classic game *Super Mario Bros*. The agent is built using Python and the Stable Baselines3 library, which provides reliable implementations of state-of-the-art RL algorithms.

The primary goal is to train a Convolutional Neural Network (CNN) to process raw game frames and make decisions, effectively teaching the AI to navigate levels, avoid enemies, and maximize its score. The project includes a comprehensive training script, a real-time monitoring dashboard, and a script to visually evaluate the trained agent's performance.

## Technology Stack

*   **Core Language:** Python 3.12
*   **Reinforcement Learning:**
    *   `stable-baselines3`: For the Proximal Policy Optimization (PPO) algorithm.
    *   `gymnasium`: The toolkit for developing and comparing reinforcement learning environments.
    *   `gym-super-mario-bros`: The Super Mario Bros. environment for Gymnasium.
*   **Web Dashboard:**
    *   `Flask`: A lightweight web framework for the monitoring application.
    *   `Chart.js`: For rendering the live reward history graph.
    *   `pandas`: For processing and preparing the reward data from logs.
*   **Game Interaction & Preprocessing:**
    *   `opencv-python`: For image preprocessing (resizing and grayscaling frames).
    *   `pyautogui`: Used in a utility script to prevent the system from sleeping during long training sessions.
*   **Environment Management:** `venv`

## Project Structure

```
smart_bot/
├── data/
│   ├── monitor_data.json   # Live status of the training process (timesteps, rewards, etc.)
│   └── training_log.txt    # Raw output from the training script.
├── logs/
│   └── *monitor.csv        # CSV file with detailed episode data (reward, length, time). Used for the graph.
├── models/
│   ├── mario_model.zip     # The saved, trained PPO model.
│   └── checkpoints/        # Checkpoints of the model saved during training.
├── src/
│   ├── train_mario.py      # Main script for training the PPO agent.
│   ├── play_mario.py       # Script to watch the trained agent play the game.
│   └── joypad_space.py     # Custom wrapper to simplify the game's action space.
├── web/
│   └── monitor_app.py      # Flask application for the real-time monitoring dashboard.
├── venv/                   # Python virtual environment.
├── README.md               # This file.
├── requirements.txt        # List of Python dependencies.
└── start_monitor.py        # Helper script to launch the web monitor.
```

## Training Process

The training is handled by `src/train_mario.py`.

1.  **Environment Setup:** The script initializes the `SuperMarioBros-v0` environment.
2.  **Preprocessing:** Each game frame is heavily preprocessed to make it suitable for the CNN:
    *   **Action Space Simplification:** The complex controller is mapped to a few simple movements (e.g., run right, jump right).
    *   **Frame Stacking:** 4 consecutive frames are stacked together to give the model a sense of motion.
    *   **Resizing:** Frames are resized to a smaller 84x84 resolution.
    *   **Grayscaling:** Frames are converted to grayscale to reduce the dimensionality of the input.
3.  **Algorithm:** The **Proximal Policy Optimization (PPO)** algorithm from Stable Baselines3 is used with a `CnnPolicy`. This policy is ideal for tasks where the input is image-based.
4.  **Callbacks & Logging:**
    *   A custom callback saves model checkpoints periodically.
    *   It continuously updates `data/monitor_data.json` with the latest stats (timesteps, episode count, best reward).
    *   The `Monitor` wrapper automatically logs detailed episode statistics to a `.csv` file in the `logs/` directory.

## Monitoring Dashboard

A Flask-based web application (`web/monitor_app.py`) provides a real-time dashboard to monitor the training process.

**Features:**
*   **Live Stats:** Displays total timesteps, episodes completed, best reward, and last reward.
*   **System Status:** Shows whether the training is `IDLE`, `STARTING`, or `TRAINING`.
*   **Reward History Graph:** A live-updating line chart that visualizes the reward for the last 100 episodes, providing a clear view of the agent's learning trend.
*   **System Log:** A view of the latest output from the training script.
*   **Controls:** Buttons to `START` and `STOP` the training process gracefully.

## Setup and Usage

1.  **Create and Activate Virtual Environment:**
    ```bash
    # Ensure you are in the smart_bot directory
    python -m venv venv
    .\venv\Scripts\activate
    ```

2.  **Install Dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Start the Monitoring Dashboard:**
    ```bash
    python start_monitor.py
    ```
    Then, open a web browser to `http://localhost:5002`.

4.  **Start Training:**
    Use the "START" button on the web dashboard to begin the training process.

5.  **Evaluate the Agent:**
    Once a `mario_model.zip` file exists, you can watch the trained agent play by running:
    ```bash
    python src/play_mario.py
    ```
```