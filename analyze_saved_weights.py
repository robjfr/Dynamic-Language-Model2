"""
Analyze lateral inhibitory connectivity from saved network weights
"""

import numpy as np
import matplotlib.pyplot as plt
import pickle
import sys

if len(sys.argv) < 2:
    print("Usage: python analyze_saved_weights.py <weights_file.pkl>")
    sys.exit(1)

weights_file = sys.argv[1]

print("=" * 80)
print("SAVED WEIGHTS CONNECTIVITY ANALYSIS")
print("=" * 80)

# Load weights from file
print(f"\n📂 Loading weights from: {weights_file}")
with open(weights_file, 'rb') as f:
    weights_data = pickle.load(f)

print(f"✅ Loaded weights from simulation time: {weights_data['simulation_time']:.1f} ms")

# Extract lateral inhibitory weights
pre_neurons = weights_data['lateral_inhibitory']['i']
post_neurons = weights_data['lateral_inhibitory']['j']
weights = weights_data['lateral_inhibitory']['w']

print(f"\n📊 Total lateral inhibitory synapses: {len(pre_neurons)}")
print(f"📊 Weight range: {np.min(weights):.6f} - {np.max(weights):.6f}")
print(f"📊 Mean weight: {np.mean(weights):.6f}")
print(f"📊 Std weight: {np.std(weights):.6f}")
print(f"📊 Weight heterogeneity (CV): {np.std(weights)/np.mean(weights):.6f}")

# Check if weights have changed from initial uniform values
initial_weight = 0.001
changed_weights = np.abs(weights - initial_weight) > 1e-6
n_changed = np.sum(changed_weights)
print(f"\n📊 Weights changed from initial (0.001): {n_changed}/{len(weights)} ({100*n_changed/len(weights):.2f}%)")

if n_changed == 0:
    print("\n⚠️  WARNING: No weights have changed from initial values!")
    print("   Lateral inhibitory weights are static (no plasticity).")
else:
    print(f"\n✅ Weights have evolved! {n_changed} connections changed.")

# Analyze connectivity distribution
outgoing_counts = {}
incoming_counts = {}

for pre, post in zip(pre_neurons, post_neurons):
    if pre < 780:
        outgoing_counts[pre] = outgoing_counts.get(pre, 0) + 1
    if post < 780:
        incoming_counts[post] = incoming_counts.get(post, 0) + 1

# Analyze weight distribution per neuron
weak_threshold = 0.003
strong_threshold = 0.010

weak_incoming = {}
medium_incoming = {}
strong_incoming = {}

for pre, post, weight in zip(pre_neurons, post_neurons, weights):
    if pre < 780 and post < 780:
        if weight < weak_threshold:
            weak_incoming[post] = weak_incoming.get(post, 0) + 1
        elif weight < strong_threshold:
            medium_incoming[post] = medium_incoming.get(post, 0) + 1
        else:
            strong_incoming[post] = strong_incoming.get(post, 0) + 1

print("\n" + "=" * 80)
print("CONNECTIVITY STATISTICS")
print("=" * 80)

# Weight-based analysis
weak_in_counts = np.array([weak_incoming.get(i, 0) for i in range(780)])
medium_in_counts = np.array([medium_incoming.get(i, 0) for i in range(780)])
strong_in_counts = np.array([strong_incoming.get(i, 0) for i in range(780)])

print(f"\n📊 WEAK INCOMING connections (weight < {weak_threshold}) per neuron:")
print(f"   Min: {np.min(weak_in_counts)}")
print(f"   Max: {np.max(weak_in_counts)}")
print(f"   Mean: {np.mean(weak_in_counts):.2f}")
print(f"   Std: {np.std(weak_in_counts):.2f}")
print(f"   Median: {np.median(weak_in_counts):.2f}")
if np.mean(weak_in_counts) > 0:
    print(f"   CV (Coefficient of Variation): {np.std(weak_in_counts)/np.mean(weak_in_counts):.4f}")

print(f"\n📊 MEDIUM INCOMING connections ({weak_threshold} <= weight < {strong_threshold}) per neuron:")
print(f"   Min: {np.min(medium_in_counts)}")
print(f"   Max: {np.max(medium_in_counts)}")
print(f"   Mean: {np.mean(medium_in_counts):.2f}")
print(f"   Std: {np.std(medium_in_counts):.2f}")

print(f"\n📊 STRONG INCOMING connections (weight >= {strong_threshold}) per neuron:")
print(f"   Min: {np.min(strong_in_counts)}")
print(f"   Max: {np.max(strong_in_counts)}")
print(f"   Mean: {np.mean(strong_in_counts):.2f}")
print(f"   Std: {np.std(strong_in_counts):.2f}")

# Analyze by letter group
letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
neurons_per_letter = 30

print("\n" + "=" * 80)
print("CONNECTIVITY BY LETTER GROUP")
print("=" * 80)

letter_stats = []
for letter_idx in range(26):
    letter = letters[letter_idx]
    neuron_start = letter_idx * neurons_per_letter
    neuron_end = neuron_start + neurons_per_letter

    letter_weak_in = weak_in_counts[neuron_start:neuron_end]
    letter_medium_in = medium_in_counts[neuron_start:neuron_end]
    letter_strong_in = strong_in_counts[neuron_start:neuron_end]

    letter_stats.append({
        'letter': letter,
        'weak_in_mean': np.mean(letter_weak_in),
        'weak_in_std': np.std(letter_weak_in),
        'medium_in_mean': np.mean(letter_medium_in),
        'strong_in_mean': np.mean(letter_strong_in)
    })

# Sort by variability
letter_stats.sort(key=lambda x: x['weak_in_std'], reverse=True)

print(f"\n📊 Top 10 letters by VARIABILITY in weak incoming connections:")
for i, stat in enumerate(letter_stats[:10]):
    cv = stat['weak_in_std']/stat['weak_in_mean'] if stat['weak_in_mean'] > 0 else 0
    print(f"   {i+1}. {stat['letter']}: mean={stat['weak_in_mean']:.1f}, "
          f"std={stat['weak_in_std']:.2f}, CV={cv:.4f}")

# Identify neurons with extreme connectivity
print("\n" + "=" * 80)
print("NEURONS WITH EXTREME WEAK CONNECTIVITY (INHIBITORY HOLES)")
print("=" * 80)

sorted_neurons = sorted(range(780), key=lambda x: weak_in_counts[x], reverse=True)
print(f"\n📊 Top 10 neurons with MOST weak incoming connections (biggest holes):")
for i in range(10):
    neuron = sorted_neurons[i]
    letter = letters[neuron // neurons_per_letter]
    local_idx = neuron % neurons_per_letter
    print(f"   {i+1}. Neuron {neuron} ({letter}{local_idx}): "
          f"{weak_in_counts[neuron]} weak, {medium_in_counts[neuron]} medium, "
          f"{strong_in_counts[neuron]} strong")

print(f"\n📊 Bottom 10 neurons with FEWEST weak incoming connections (strongest inhibition):")
for i in range(9, -1, -1):
    neuron = sorted_neurons[-(i+1)]
    letter = letters[neuron // neurons_per_letter]
    local_idx = neuron % neurons_per_letter
    print(f"   {10-i}. Neuron {neuron} ({letter}{local_idx}): "
          f"{weak_in_counts[neuron]} weak, {medium_in_counts[neuron]} medium, "
          f"{strong_in_counts[neuron]} strong")

# Create visualization
print("\n" + "=" * 80)
print("CREATING VISUALIZATIONS")
print("=" * 80)

fig, axes = plt.subplots(2, 3, figsize=(18, 10))
fig.suptitle(f'Lateral Inhibitory Connectivity Analysis\n(Saved weights from {weights_data["simulation_time"]:.0f}ms simulation)',
             fontsize=16, fontweight='bold')

# 1. Weight distribution histogram
ax = axes[0, 0]
ax.hist(weights, bins=100, alpha=0.7, color='blue', edgecolor='black')
ax.axvline(np.mean(weights), color='red', linestyle='--', label=f'Mean: {np.mean(weights):.6f}')
ax.axvline(weak_threshold, color='orange', linestyle='--', label=f'Weak threshold: {weak_threshold}')
ax.set_xlabel('Weight Value')
ax.set_ylabel('Number of Connections')
ax.set_title('Weight Distribution')
ax.legend()
ax.grid(True, alpha=0.3)

# 2. Distribution of weak incoming connections
ax = axes[0, 1]
ax.hist(weak_in_counts, bins=50, alpha=0.7, color='orange', edgecolor='black')
ax.axvline(np.mean(weak_in_counts), color='red', linestyle='--', label=f'Mean: {np.mean(weak_in_counts):.1f}')
ax.axvline(np.median(weak_in_counts), color='blue', linestyle='--', label=f'Median: {np.median(weak_in_counts):.1f}')
ax.set_xlabel(f'Number of Weak Incoming Connections (< {weak_threshold})')
ax.set_ylabel('Number of Neurons')
ax.set_title('Distribution of Inhibitory Holes')
ax.legend()
ax.grid(True, alpha=0.3)

# 3. Weight strength categories per neuron
ax = axes[0, 2]
x_pos = np.arange(3)
means = [np.mean(weak_in_counts), np.mean(medium_in_counts), np.mean(strong_in_counts)]
stds = [np.std(weak_in_counts), np.std(medium_in_counts), np.std(strong_in_counts)]
colors = ['orange', 'yellow', 'red']
labels = [f'Weak\n(<{weak_threshold})', f'Medium\n({weak_threshold}-{strong_threshold})', f'Strong\n(>={strong_threshold})']
bars = ax.bar(x_pos, means, yerr=stds, capsize=5, alpha=0.7, color=colors)
ax.set_ylabel('Mean Connections per Neuron')
ax.set_title('Connection Strength Distribution')
ax.set_xticks(x_pos)
ax.set_xticklabels(labels)
ax.grid(True, alpha=0.3, axis='y')

# 4. Heatmap of weak incoming connections
ax = axes[1, 0]
weak_in_2d = weak_in_counts.reshape((26, 30))
im = ax.imshow(weak_in_2d, cmap='Oranges', aspect='auto')
ax.set_xlabel('Neuron within Letter')
ax.set_ylabel('Letter')
ax.set_title(f'Weak Incoming Connections Heatmap (< {weak_threshold})')
ax.set_yticks(range(26))
ax.set_yticklabels(list(letters))
plt.colorbar(im, ax=ax, label='Weak Connection Count')

# 5. Letter-level statistics
ax = axes[1, 1]
letter_names = [stat['letter'] for stat in letter_stats[:15]]
letter_means = [stat['weak_in_mean'] for stat in letter_stats[:15]]
letter_stds = [stat['weak_in_std'] for stat in letter_stats[:15]]
x_pos = np.arange(len(letter_names))
bars = ax.bar(x_pos, letter_means, yerr=letter_stds, capsize=3, alpha=0.7, color='orange')
ax.set_ylabel('Mean Weak Connections')
ax.set_xlabel('Letter (sorted by variability)')
ax.set_title('Top 15 Letters by Weak Connection Variability')
ax.set_xticks(x_pos)
ax.set_xticklabels(letter_names)
ax.grid(True, alpha=0.3, axis='y')

# 6. Coefficient of variation by letter
ax = axes[1, 2]
cvs = [stat['weak_in_std']/stat['weak_in_mean'] if stat['weak_in_mean'] > 0 else 0
       for stat in letter_stats]
letter_order = [stat['letter'] for stat in letter_stats]
ax.bar(range(26), cvs, alpha=0.7, color='purple')
ax.set_xlabel('Letter (sorted by variability)')
ax.set_ylabel('Coefficient of Variation (CV)')
ax.set_title('Variability in Weak Connections by Letter')
ax.set_xticks(range(0, 26, 3))
ax.set_xticklabels([letter_order[i] for i in range(0, 26, 3)])
ax.grid(True, alpha=0.3, axis='y')

plt.tight_layout()
output_file = weights_file.replace('.pkl', '_connectivity_analysis.png')
plt.savefig(output_file, dpi=150, bbox_inches='tight')
print(f"✅ Saved visualization to '{output_file}'")

plt.show()

print("\n" + "=" * 80)
print("ANALYSIS COMPLETE")
print("=" * 80)
print("\n🔍 Key Findings:")
print(f"   • Weight heterogeneity (std/mean): {np.std(weights)/np.mean(weights):.6f}")
if np.mean(weak_in_counts) > 0:
    print(f"   • Weak connection variability (CV): {np.std(weak_in_counts)/np.mean(weak_in_counts):.4f}")
if np.std(weak_in_counts) > 1.0:
    print("   ✅ Significant heterogeneity in weak connections - holes are non-uniform!")
    print("   → Poisson input should preferentially activate neurons with more holes")
elif n_changed > 0:
    print("   ⚙️  Some heterogeneity present - connections have evolved")
    print(f"   → {100*n_changed/len(weights):.1f}% of connections changed from initial values")
else:
    print("   ⚠️  Very low heterogeneity - connections are still uniform")
    print("   → Lateral inhibitory weights are not plastic in this network")
