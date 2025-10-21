#!/usr/bin/env python3
"""
Debug script to examine global inhibitory synapse connections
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

# Examine global inhibitory synapse connections
print("\n" + "=" * 80)
print("Global Inhibitory Synapse Connections")
print("=" * 80)

# Get connection indices
i_indices = network.global_inhibitory_synapses.i[:]  # Presynaptic (inhibitory neurons)
j_indices = network.global_inhibitory_synapses.j[:]  # Postsynaptic (representation neurons)

print(f"Total connections: {len(i_indices)}")
print(f"Inhibitory neurons (source): {network.config['num_inhibitory_neurons']} total (indices 0-{network.config['num_inhibitory_neurons']-1})")
print(f"Representation neurons (target): {network.config['num_representation_neurons']} total (indices 0-{network.config['num_representation_neurons']-1})")

# Analyze postsynaptic neuron distribution
print(f"\nPostsynaptic neuron statistics:")
print(f"  Min postsynaptic neuron: {np.min(j_indices)}")
print(f"  Max postsynaptic neuron: {np.max(j_indices)}")
print(f"  Unique postsynaptic neurons: {len(np.unique(j_indices))}")

# Check if J and K neurons are being targeted
# With 80 neurons/letter:
# J (letter 9): neurons 720-799
# K (letter 10): neurons 800-879
j_neurons = set(range(720, 800))  # Letter J
k_neurons = set(range(800, 880))  # Letter K
c_neurons = set(range(160, 240))  # Letter C
a_neurons = set(range(0, 80))     # Letter A
t_neurons = set(range(1520, 1600))  # Letter T

j_targets = [n for n in j_indices if n in j_neurons]
k_targets = [n for n in j_indices if n in k_neurons]
c_targets = [n for n in j_indices if n in c_neurons]
a_targets = [n for n in j_indices if n in a_neurons]
t_targets = [n for n in j_indices if n in t_neurons]

print(f"\nInhibitory connections to specific letter neurons:")
print(f"  Letter A (0-79): {len(a_targets)} connections")
print(f"  Letter C (160-239): {len(c_targets)} connections")
print(f"  Letter J (720-799): {len(j_targets)} connections")
print(f"  Letter K (800-879): {len(k_targets)} connections")
print(f"  Letter T (1520-1599): {len(t_targets)} connections")

# Check presynaptic neuron distribution
print(f"\nPresynaptic neuron statistics:")
print(f"  Min presynaptic neuron: {np.min(i_indices)}")
print(f"  Max presynaptic neuron: {np.max(i_indices)}")
print(f"  Unique presynaptic neurons: {len(np.unique(i_indices))}")

# Show sample connections
print(f"\nFirst 20 connections (inhibitory_neuron -> representation_neuron):")
for idx in range(min(20, len(i_indices))):
    print(f"  {i_indices[idx]:3d} -> {j_indices[idx]:4d}")

print("\n" + "=" * 80)
