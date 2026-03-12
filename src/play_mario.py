import gymnasium as gym
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecFrameStack
import gym_super_mario_bros
from gym_super_mario_bros.actions import SIMPLE_MOVEMENT
from gymnasium.wrappers import GrayscaleObservation, ResizeObservation
from shimmy.openai_gym_compatibility import GymV21CompatibilityV0
from joypad_space import JoypadSpace
import os
import sys

# Add src to path to import joypad_space
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from joypad_space import JoypadSpace
except ImportError:
    from src.joypad_space import JoypadSpace

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, 'models', 'mario_model')

def make_env():
    # Create env without render_mode (old gym style)
    env = gym_super_mario_bros.make('SuperMarioBros-v0')
    
    # Unwrap to remove the TimeLimit wrapper which crashes with gym 0.26+
    env = env.unwrapped
    
    # Wrap with Shimmy for compatibility AND specify render_mode
    env = GymV21CompatibilityV0(env=env, render_mode='human')
        
    env = JoypadSpace(env, SIMPLE_MOVEMENT)
    
    # Preprocessing: Resize FIRST, then Grayscale
    env = ResizeObservation(env, (84, 84))
    env = GrayscaleObservation(env, keep_dim=True)
    return env

def main():
    model_file = MODEL_PATH + ".zip"
    if not os.path.exists(model_file):
        print(f"Model not found at {model_file}")
        print("Please train the model first using the Monitor App.")
        return

    print(f"Loading model from {model_file}...")

    # Create the environment
    env = DummyVecEnv([make_env])
    env = VecFrameStack(env, n_stack=4, channels_order='last')

    # Load the model
    model = PPO.load(model_file, env=env)

    obs = env.reset()
    done = False
    
    print("Playing Mario with AI... Press Ctrl+C to stop.")
    try:
        while True:
            action, _states = model.predict(obs)
            obs, rewards, dones, info = env.step(action)
            
            # Render the environment
            env.render()

    except KeyboardInterrupt:
        print("\nStopped playing.")
    finally:
        env.close()

if __name__ == '__main__':
    main()
