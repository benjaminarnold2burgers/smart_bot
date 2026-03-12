import sys
import os
import glob
import json
import time

# Debug: Print Python executable being used
print(f"Running with Python: {sys.executable}")

try:
    import gymnasium as gym
except ImportError:
    print("Error: 'gymnasium' module not found.")
    sys.exit(1)

from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecFrameStack
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.callbacks import BaseCallback

# Import gym_super_mario_bros and the Joypad wrapper
import gym_super_mario_bros
from gym_super_mario_bros.actions import SIMPLE_MOVEMENT
from shimmy.openai_gym_compatibility import GymV21CompatibilityV0

# Import wrappers to process the game frames
from gymnasium.wrappers import GrayscaleObservation, ResizeObservation, TimeLimit as GymnasiumTimeLimit

# Import local JoypadSpace
try:
    from joypad_space import JoypadSpace
except ImportError:
    from src.joypad_space import JoypadSpace

# 1. Setup paths for saving models and logs
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKPOINT_DIR = os.path.join(BASE_DIR, 'models', 'checkpoints')
LOG_DIR = os.path.join(BASE_DIR, 'logs')
DATA_DIR = os.path.join(BASE_DIR, 'data')
DATA_FILE = os.path.join(DATA_DIR, 'monitor_data.json')
STOP_FILE = os.path.join(DATA_DIR, 'stop_signal.txt')
MODEL_PATH = os.path.join(BASE_DIR, 'models', 'mario_model')

os.makedirs(CHECKPOINT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)

# Training Configuration
TRAINING_TIMESTEPS = 1_000_000 # Total timesteps for a training run
SAVE_FREQ = 50000 # Save model every N steps (increased from 10000)

def update_monitor_status(status, data=None):
    try:
        current_data = {"timesteps": 0, "episodes": 0, "best_reward": 0, "last_reward": 0}
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r') as f:
                try:
                    current_data = json.load(f)
                except: pass
        
        current_data["status"] = status
        if data:
            current_data.update(data)
            
        with open(DATA_FILE, 'w') as f:
            json.dump(current_data, f)
    except Exception as e:
        print(f"Error updating monitor status: {e}")

# 2. Create the environment function
def make_env():
    ### MCLUVIN ###
    # Create the Super Mario Bros environment (this returns a gym.wrappers.time_limit.TimeLimit)
    # Removed render_mode='rgb_array' as SuperMarioBrosEnv.__init__() does not accept it directly.
    # We will get the unwrapped environment first.
    env = gym_super_mario_bros.make('SuperMarioBros-v0')

    # Get the original max_episode_steps from the gym.Env spec
    max_episode_steps = env.spec.max_episode_steps if env.spec else None

    # Unwrap the gym.wrappers.time_limit.TimeLimit to get the base SuperMarioBrosEnv (which is a gym.Env)
    base_gym_env = env.unwrapped

    # Explicitly wrap the base gym.Env with GymV21CompatibilityV0 to convert it to a gymnasium.Env
    gymnasium_compatible_env = GymV21CompatibilityV0(env=base_gym_env, env_id=None)

    # Re-apply the TimeLimit wrapper, but this time from gymnasium, if it was present originally
    if max_episode_steps is not None:
        env = GymnasiumTimeLimit(gymnasium_compatible_env, max_episode_steps=max_episode_steps)
    else:
        env = gymnasium_compatible_env

    # Now, env should be a proper gymnasium.Env, ready for other gymnasium wrappers
    # or gymnasium-compatible wrappers like JoypadSpace.

    # Simplify the controls
    env = JoypadSpace(env, SIMPLE_MOVEMENT)

    # Preprocessing: Resize FIRST, then Grayscale
    env = ResizeObservation(env, (84, 84))
    env = GrayscaleObservation(env, keep_dim=True)
    
    # Monitor wrapper to record episode stats to a file
    log_file = os.path.join(LOG_DIR, "monitor.csv")
    env = Monitor(env, log_file)
    
    return env

# 3. Callback to save the model every N steps AND update monitor
class TrainAndLoggingCallback(BaseCallback):
    def __init__(self, check_freq, save_path, verbose=1):
        super(TrainAndLoggingCallback, self).__init__(verbose)
        self.check_freq = check_freq
        self.save_path = save_path
        self.best_reward = -float('inf')
        self.episode_count = 0

    def _init_callback(self):
        if self.save_path is not None:
            os.makedirs(self.save_path, exist_ok=True)
        update_monitor_status("TRAINING")
        
        # Load current best from JSON to preserve history
        current_json_best = -float('inf')
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r') as f:
                try:
                    data = json.load(f)
                    current_json_best = data.get("best_reward", -float('inf'))
                except: pass
        
        self.best_reward = current_json_best

    def _on_step(self) -> bool:
        # Check for stop signal
        if os.path.exists(STOP_FILE):
            print("Stop signal received! Stopping training gracefully...")
            return False

        # Check for episode completion in 'infos'
        # 'infos' is a list of info dicts, one for each env
        if 'infos' in self.locals:
            for info in self.locals['infos']:
                if 'episode' in info:
                    # Episode finished!
                    episode_reward = info['episode']['r']
                    episode_length = info['episode']['l']
                    self.episode_count += 1
                    
                    if episode_reward > self.best_reward:
                        self.best_reward = episode_reward
                    
                    print(f"Episode finished! Reward: {episode_reward}, Length: {episode_length}")
                    
                    # Update monitor data immediately
                    data = {
                        "timesteps": self.num_timesteps,
                        "episodes": self.episode_count,
                        "best_reward": self.best_reward,
                        "last_reward": episode_reward
                    }
                    update_monitor_status("TRAINING", data)

        # Update timesteps periodically even if no episode finishes
        if self.n_calls % 5000 == 0: # Reduced write frequency
            try:
                current_data = {}
                if os.path.exists(DATA_FILE):
                    with open(DATA_FILE, 'r') as f:
                        try:
                            current_data = json.load(f)
                        except: pass
                
                current_data["timesteps"] = self.num_timesteps
                current_data["status"] = "TRAINING"
                
                # Ensure we don't overwrite best_reward with a lower value
                if "best_reward" in current_data:
                     if self.best_reward > current_data["best_reward"]:
                         current_data["best_reward"] = self.best_reward
                else:
                    current_data["best_reward"] = self.best_reward

                with open(DATA_FILE, 'w') as f:
                    json.dump(current_data, f)
            except:
                pass

        # Save model periodically
        if self.n_calls % self.check_freq == 0:
            model_path = os.path.join(self.save_path, f'best_model_{self.n_calls}')
            self.model.save(model_path)
            
        return True

# 4. Main training loop
def main():
    # Remove stop signal if exists
    if os.path.exists(STOP_FILE):
        os.remove(STOP_FILE)

    update_monitor_status("STARTING")

    # Create and wrap the environment
    env = DummyVecEnv([make_env])
    env = VecFrameStack(env, n_stack=4, channels_order='last')

    # Check if a saved model exists
    model_path_zip = MODEL_PATH + ".zip"
    if os.path.exists(model_path_zip):
        print(f"Loading existing model from {model_path_zip}...")
        try:
            # Load the model but attach the NEW environment
            model = PPO.load(model_path_zip, env=env, verbose=1, tensorboard_log=LOG_DIR)
            print("Model loaded successfully! Resuming training...")
        except Exception as e:
            print(f"Error loading model: {e}. Starting fresh.")
            model = PPO('CnnPolicy', env, verbose=1, tensorboard_log=LOG_DIR, learning_rate=0.000001, n_steps=4096, batch_size=128) # Updated hyperparameters
    else:
        print("No existing model found. Starting fresh training...")
        model = PPO('CnnPolicy', env, verbose=1, tensorboard_log=LOG_DIR, learning_rate=0.000001, n_steps=4096, batch_size=128) # Updated hyperparameters

    # Train the agent
    callback = TrainAndLoggingCallback(check_freq=SAVE_FREQ, save_path=CHECKPOINT_DIR) # Use SAVE_FREQ
    
    print("Starting training...")
    update_monitor_status("TRAINING")
    
    try:
        # Train for configured timesteps
        model.learn(total_timesteps=TRAINING_TIMESTEPS, callback=callback, reset_num_timesteps=False)
        print("Training finished!")
    except KeyboardInterrupt:
        print("Training interrupted manually.")
    finally:
        update_monitor_status("IDLE")
    
    model.save(MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")

if __name__ == '__main__':
    main()
