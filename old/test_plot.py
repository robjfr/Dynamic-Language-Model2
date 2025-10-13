#!/usr/bin/env python3
"""
Simple test to verify plotting works
"""
import matplotlib.pyplot as plt
import numpy as np

# Create test data similar to what the raster plot should show
spike_times = np.array([10, 15, 20, 25, 30, 50, 55, 60])  # ms
neuron_ids = np.array([60, 65, 70, 75, 80, 120, 125, 130])  # C and A neurons
colors = ['red', 'red', 'red', 'red', 'red', 'blue', 'blue', 'blue']

fig, ax = plt.subplots(figsize=(10, 6))
scatter = ax.scatter(spike_times, neuron_ids, c=colors, s=50, alpha=0.7)

ax.set_xlim(0, 300)
ax.set_ylim(0, 780)
ax.set_xlabel('Time (ms)')
ax.set_ylabel('Neuron Index')
ax.set_title('Test Raster Plot')
ax.grid(True, alpha=0.3)

print(f"Plotted {len(spike_times)} test spikes")
print(f"Time range: {min(spike_times)}-{max(spike_times)} ms")
print(f"Neuron range: {min(neuron_ids)}-{max(neuron_ids)}")

plt.show()
plt.savefig('test_plot.png', dpi=150, bbox_inches='tight')
print("Saved test_plot.png")