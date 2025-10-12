#!/usr/bin/env python3
"""
Configuration for Clean Brian2 HRR Network
"""

from dataclasses import dataclass
from brian2 import ms, Hz

@dataclass
class NetworkConfig:
    """Configuration for HRR network parameters"""

    # Network size (match NEST: 30 neurons per letter × 26 letters = 780)
    num_representation_neurons: int = 780
    num_inhibitory_neurons: int = 50

    # Simulation parameters
    simulation_time: float = 1000  # ms
    input_rate: float = 50  # Hz

    # Synapse parameters
    taupre: float = 20  # ms
    taupost: float = 20  # ms
    eta_forward: float = 0.01
    eta_backward: float = 0.01
    alpha_forward: float = 1.0
    alpha_backward: float = 2.0
    activity_threshold: float = 0.1
    wmax: float = 20.0
    wmin: float = 0.0

    # Connectivity
    forward_connection_prob: float = 0.1
    backward_connection_prob: float = 0.2
    inhibitory_connection_prob: float = 0.3

    def to_brian2_dict(self):
        """Convert to dictionary with Brian2 units"""
        return {
            'num_representation_neurons': self.num_representation_neurons,
            'num_inhibitory_neurons': self.num_inhibitory_neurons,
            'simulation_time': self.simulation_time,
            'input_rate': self.input_rate,
            'taupre': self.taupre * ms,
            'taupost': self.taupost * ms,
            'eta_forward': self.eta_forward,
            'eta_backward': self.eta_backward,
            'alpha_forward': self.alpha_forward,
            'alpha_backward': self.alpha_backward,
            'activity_threshold': self.activity_threshold,
            'wmax': self.wmax,
            'wmin': self.wmin,
        }

@dataclass
class ExperimentConfig:
    """Configuration for experimental parameters"""

    # Trial parameters
    n_trials: int = 1
    trial_duration_ms: int = 1000

    # Input parameters
    word: str = "cat"
    input_duration_ms: int = 200
    input_start_ms: int = 100
    input_rate_hz: int = 80

    # Output parameters
    save_plots: bool = True
    save_data: bool = True
    output_dir: str = "results"

    def __post_init__(self):
        """Validate configuration"""
        if self.n_trials < 0:
            raise ValueError("n_trials must be non-negative")
        if self.trial_duration_ms < self.input_start_ms + self.input_duration_ms:
            raise ValueError("Trial duration too short for input stimulus")

# Default configurations
DEFAULT_NETWORK = NetworkConfig()
DEFAULT_EXPERIMENT = ExperimentConfig()

def get_small_network_config():
    """Get configuration for small network (faster testing)"""
    return NetworkConfig(
        num_representation_neurons=100,
        num_inhibitory_neurons=25,
        simulation_time=500
    )

def get_large_network_config():
    """Get configuration for large network (research)"""
    return NetworkConfig(
        num_representation_neurons=500,
        num_inhibitory_neurons=125,
        simulation_time=2000
    )