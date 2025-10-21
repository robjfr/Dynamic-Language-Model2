#!/usr/bin/env python3
"""
Debug script to check inhibitory neuron IDs and how they relate to representation neurons
"""

import sys
sys.path.insert(0, '/Users/rob/Dropbox/workProjects/neurosymbolic-code/neural_simulation_brian2')

from network.brian2_inhib_network import HRRNetwork
import numpy as np

# Create network with 80 neurons per letter
print("=" * 80)
print("Creating HRR Network with 80 neurons per letter")
print("=" * 80)
network = HRRNetwork()

print("\n" + "=" * 80)
print("Neuron Group Information")
print("=" * 80)

print(f"\nRepresentation neurons:")
print(f"  NeuronGroup size: {len(network.representation_neurons)}")
print(f"  Expected: {network.config['num_representation_neurons']}")
print(f"  Indices: 0 to {len(network.representation_neurons)-1}")

print(f"\nInhibitory neurons:")
print(f"  NeuronGroup size: {len(network.inhibitory_neurons)}")
print(f"  Expected: {network.config['num_inhibitory_neurons']}")
print(f"  Indices: 0 to {len(network.inhibitory_neurons)-1}")

print(f"\n⚠️  IMPORTANT: Inhibitory neurons are in a SEPARATE NeuronGroup!")
print(f"  They have their own index space (0-49)")
print(f"  They are NOT part of the representation neuron indices")

print("\n" + "=" * 80)
print("Key Issue Check")
print("=" * 80)
print(f"\nWith 80 neurons/letter:")
print(f"  Letter J (index 9): neurons {9*80} to {10*80-1}")
print(f"  Letter K (index 10): neurons {10*80} to {11*80-1}")
print(f"\nInhibitory neurons: indices 0-49 (in their own NeuronGroup)")
print(f"\n❓ Question: Are inhibitory neuron indices somehow being")
print(f"   interpreted as representation neuron indices?")

print("\n" + "=" * 80)
