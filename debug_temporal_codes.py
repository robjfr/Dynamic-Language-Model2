#!/usr/bin/env python3
"""
Debug script to check temporal code generation for 80 neurons per letter
"""

from network.brian2_inhib_network import HRRNetwork

# Create network with 80 neurons per letter
print("=" * 80)
print("Creating HRR Network with 80 neurons per letter")
print("=" * 80)
network = HRRNetwork()

# Check letter 'c' temporal code
print("\n" + "=" * 80)
print("Checking letter 'c' temporal code")
print("=" * 80)
c_code = network.letter_temporal_codes['c']
print(f"Letter 'c' neurons: {len(c_code['neurons'])} neurons")
print(f"First 10 neurons: {c_code['neurons'][:10]}")
print(f"Last 10 neurons: {c_code['neurons'][-10:]}")
print(f"Min neuron ID: {min(c_code['neurons'])}")
print(f"Max neuron ID: {max(c_code['neurons'])}")
print(f"Unique neurons: {len(set(c_code['neurons']))}")
print(f"Number of delays: {len(c_code['delays'])}")
print(f"Min delay: {min(c_code['delays']):.2f}ms")
print(f"Max delay: {max(c_code['delays']):.2f}ms")

# Generate word pattern for "cat"
print("\n" + "=" * 80)
print("Generating word pattern for 'cat'")
print("=" * 80)
word_pattern = network.generate_word_pattern("cat")
print(f"Total neurons stimulated: {len(word_pattern['neurons'])}")
print(f"Total spike times: {len(word_pattern['delays'])}")

# Break down by letter position
for letter_pos in [0, 1, 2]:
    letter_neurons = [n for i, n in enumerate(word_pattern['neurons']) if word_pattern['letter_positions'][i] == letter_pos]
    letter_delays = [d for i, d in enumerate(word_pattern['delays']) if word_pattern['letter_positions'][i] == letter_pos]
    letter_name = "cat"[letter_pos]
    print(f"\nLetter '{letter_name}' (position {letter_pos}):")
    print(f"  Neurons: {len(letter_neurons)}")
    print(f"  First 10: {letter_neurons[:10]}")
    print(f"  Last 10: {letter_neurons[-10:]}")
    print(f"  Min neuron: {min(letter_neurons)}")
    print(f"  Max neuron: {max(letter_neurons)}")
    print(f"  Delay range: {min(letter_delays):.2f} - {max(letter_delays):.2f}ms")

print("\n" + "=" * 80)
