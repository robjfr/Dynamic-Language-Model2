# Dynamic-Language-Model2

A Brian2-based spiking neural network implementation for learning and recognizing temporal sequences through competitive multi-delay STDP and inhibitory plasticity.

This is code instrumental in exploring the project:

https://deepfunding.ai/proposal/emergent-symbolics-dynamic-language-modeling

## Overview

This project implements a biologically-plausible neural network that learns temporal sequences (words, phrases) using:
- **Competitive multi-delay STDP**: Excitatory plasticity with multiple synaptic delays for temporal pattern learning
- **Vogels inhibitory STDP**: Inhibitory plasticity for dynamic balance and sequence discrimination
- **Interactive visualization**: Real-time control and visualization of network activity and synaptic connections

This is a major version upgrade from Dynamic-Language-Model, migrating from NEST simulator to Brian2 for improved flexibility and Python integration.

## Key Features

- **Temporal sequence learning**: Network learns to recognize and complete multi-letter sequences
- **Polychronous activation**: Neurons fire in precise temporal patterns
- **Causal synapse visualization**: Shows only synapses between causally-related spikes
- **Inhibitory hole detection**: Visualizes learned disinhibition in lateral inhibition
- **Real-time parameter control**: Adjust learning rates, drives, and inhibition during simulation
- **Network weight persistence**: Save and load trained network states

## Installation

### Requirements

- Python 3.8+
- Brian2 2.5.0+
- NumPy 1.21.0+
- SciPy 1.7.0+
- Matplotlib 3.4.0+

### Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/Dynamic-Language-Model2.git
cd Dynamic-Language-Model2

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Interactive Visualization System

Launch the interactive system with real-time visualization and control:

```bash
python brian2_main.py
```

This opens two windows:
- **Main Window**: Raster plot showing spike activity, with optional synapse overlays
- **Control Panel**: Interactive controls for word input, parameters, and network operations

### Control Panel Features

- **Word Input**: Type words or phrases to present to the network
- **Trial Control**: Run single trials or batch processing
- **Parameter Sliders**:
  - Generator drive (Poisson input rate)
  - Baseline lateral inhibition
  - Excitatory/inhibitory learning rates (requires network reset)
- **Visualization Toggles**:
  - Show excitatory synapses (causal connections only)
  - Show inhibitory holes (learned disinhibition)
  - Synapse weight threshold slider
- **Network Operations**:
  - Reset network (clears learned weights)
  - Save/load network weights

### Training Scripts

Train the network on text corpus:

```bash
python train_shakespeare.py
```

## Architecture

### Network Structure

- **Representation layer**: Letter-specific neuron groups (50 neurons per letter)
- **Generator layer**: Drives letter representations with Poisson noise
- **Lateral inhibition**: Competitive dynamics between representations
- **Multi-delay synapses**: 1-20ms delays for temporal pattern encoding

### Learning Mechanisms

1. **Excitatory STDP**: Strengthens connections between temporally-correlated activations
2. **Inhibitory STDP (Vogels)**: Creates "holes" in lateral inhibition for learned sequences
3. **Homeostatic normalization**: Maintains stable weight distributions

### Visualization

- **Causal synapse display**: Only shows synapses where post-synaptic spikes occur 0.5-20ms after pre-synaptic spikes
- **Directional arrows**: Indicate direction of causal influence
- **Inhibitory holes**: Dashed arrows show learned reduction in lateral inhibition
- **Activity histograms**: Show letter-specific firing rates and temporal patterns

## Project Structure

```
neural_simulation_brian2/
├── brian2_main.py                    # Main interactive system entry point
├── train_shakespeare.py              # Training script for text corpus
├── network/
│   ├── brian2_inhib_network.py       # Core network implementation
│   └── ...
├── nest_visualization/
│   ├── brian2_adapter.py             # Data adapter for Brian2 networks
│   ├── brian2_gui.py                 # Visualization interface
│   ├── brian2_control_panel.py       # Interactive control panel
│   └── ...
├── utils/
│   ├── config.py                     # Network configuration
│   └── ...
└── requirements.txt                  # Python dependencies
```

## Key Parameters

### Network Configuration
- `n_neurons_per_letter`: 50 (neurons representing each letter)
- `tau_exc`: 5ms (excitatory time constant)
- `tau_inh`: 10ms (inhibitory time constant)
- `generator_rate`: 100-400Hz (Poisson drive rate)

### Learning Parameters
- `eta_forward`: 0.01 (excitatory STDP learning rate)
- `eta_backward`: 0.01 (inhibitory STDP learning rate)
- `tau_stdp`: 20ms (STDP time constant)

### Synaptic Delays
- Excitatory: 1-20ms (uniform distribution)
- Inhibitory: 1ms (fixed)

## Development History

This project evolved from a NEST simulator implementation to Brian2 for:
- Better Python integration
- More flexible network architecture
- Easier parameter exploration
- Improved visualization capabilities

## Citation

If you use this code in your research, please cite:

```
Rob Freeman, https://deepfunding.ai/proposal/emergent-symbolics-dynamic-language-modeling/
```

## License

MIT License

## Contact

Rob Freeman http://www.chaoticlanguage.com
