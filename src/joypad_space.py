import gymnasium as gym
from gymnasium import spaces
import numpy as np

class JoypadSpace(gym.Wrapper):
    """An environment wrapper to convert binary to discrete action space."""

    # a mapping of buttons to binary values
    _BUTTON_MAP = {
        'right':  0b10000000,
        'left':   0b01000000,
        'down':   0b00100000,
        'up':     0b00010000,
        'start':  0b00001000,
        'select': 0b00000100,
        'B':      0b00000010,
        'A':      0b00000001,
        'NOP':    0b00000000, # Changed from 'NOOP' to 'NOP'
    }

    @classmethod
    def buttons(cls, buttons):
        """
        Return the byte actions corresponding to the given button list.

        Args:
            buttons (list): a list of lists of buttons to press

        Returns:
            (list): a list of byte actions corresponding to the buttons

        """
        return [
            sum(cls._BUTTON_MAP[b] for b in group)
            for group in buttons
        ]

    def __init__(self, env, actions):
        """
        Initialize a new binary to discrete action space wrapper.

        Args:
            env (gym.Env): the environment to wrap
            actions (list): a list of lists of buttons to press

        """
        super().__init__(env)
        # create the new action space
        self.action_space = spaces.Discrete(len(actions))
        # create the action map from the list of discrete actions
        self._action_map = self.buttons(actions)
        self._action_meanings = actions

    def step(self, action):
        """
        Take a step using the given action.

        Args:
            action (int): the discrete action to take

        Returns:
            (tuple): a tuple containing:
                - observation (np.ndarray): the new observation
                - reward (float): the reward for the step
                - done (bool): whether the episode is done
                - info (dict): a dictionary of extra information

        """
        # take the step and record the output
        return self.env.step(self._action_map[action])

    def reset(self, **kwargs):
        """
        Reset the environment.

        Returns:
            (np.ndarray): the initial observation

        """
        return self.env.reset(**kwargs)

    def get_action_meanings(self):
        """
        Return a list of actions meanings.

        Returns:
            (list): a list of graph of the action meanings

        """
        return self._action_meanings
