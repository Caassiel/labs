import numpy as np
import hashlib
import secrets
import matplotlib.pyplot as plt

### 1

N = 8
M = 16
Q = 1009
B = 20
ETA = 3

def generate_keys():
    A = np.array([
        [secrets.randbelow(Q) for _ in range(N)]
        for _ in range(M)
    ], dtype=np.int64)

    s = np.array([
        secrets.randbelow(2 * ETA + 1) - ETA
        for _ in range(N)
    ], dtype=np.int64)
    t = (A @ s) % Q

    return (A, t), s

def hash_challenge(w, mu):
    data = (",".join(map(str, w.tolist())) + "|" + str(mu)).encode("utf-8")
    digest = hashlib.sha256(data).digest()
    return 1 if digest[0] & 1 else -1

def sign(A, s, mu):
    while True:
        y = np.array([
            secrets.randbelow(2 * B + 1) - B
            for _ in range(N)
        ], dtype=np.int64)

        w = (A @ y) % Q
        c = hash_challenge(w, mu)
        z = y + c * s

        if np.all(np.abs(z) <= B + ETA):
            return (z, c)


def verify(A, t, mu, signature):
    z, c = signature

    if z.shape != (N,) or c not in (-1, 1):
        return False

    if not np.all(np.abs(z) <= B + ETA):
        return False

    w = (A @ z - c * t) % Q
    c_check = hash_challenge(w, mu)
    return c == c_check


if __name__ == "__main__":
    (A, t), s = generate_keys()
    message = "Hello, lattice cryptography!"
    signature = sign(A, s, message)
    valid = verify(A, t, message, signature)

    print("Public matrix A:")
    print(A)

    print("\nPublic key t:")
    print(t)

    print("\nSignature:")
    print("z =", signature[0])
    print("c =", signature[1])

    print("\nSignature valid:", valid)
    print("Modified message valid:",
          verify(A, t, message + "!", signature))

### 2

def generate_signature_dataset(A, s, K):
    signatures = []

    for k in range(K):
        message = f"Message number {k}"
        signature = sign(A, s, message)
        signatures.append(signature)

    return signatures


def recover_mean(signatures):
    K = len(signatures)
    values = np.array([c * z for z, c in signatures])
    return np.floor(np.sum(values, axis=0) / K).astype(np.int64)


def recover_midpoint(signatures):
    values = np.array([ c * z for z, c in signatures ])
    maximum = np.max(values, axis=0)
    minimum = np.min(values, axis=0)
    return np.floor((maximum + minimum) / 2).astype(np.int64)

def recovery_accuracy(estimate, s):
    return np.mean(estimate == s)

K_VALUES = [50, 100, 250, 500, 1500, 3000]
TRIALS = 30

def run_experiments():
    mean_results = np.zeros(len(K_VALUES))
    midpoint_results = np.zeros(len(K_VALUES))

    for trial in range(TRIALS):
        (A, t), s = generate_keys()
        signatures = generate_signature_dataset(A, s, max(K_VALUES))

        for i, K in enumerate(K_VALUES):
            subset = signatures[:K]
            s_mean = recover_mean(subset)
            s_mid = recover_midpoint(subset)
            mean_results[i] += recovery_accuracy(s_mean, s)
            midpoint_results[i] += recovery_accuracy(s_mid, s)

    mean_results /= TRIALS
    midpoint_results /= TRIALS

    return mean_results, midpoint_results

def plot_results(mean_results, midpoint_results):
    plt.figure(figsize=(9, 5))
    plt.plot(K_VALUES, mean_results, marker='o', label='Sample mean')
    plt.plot(K_VALUES, midpoint_results, marker='s', label='Midpoint of extremes')
    plt.xlabel('Number of signatures K')
    plt.ylabel('Proportion of correctly recovered coordinates')
    plt.title('Secret vector recovery accuracy')
    plt.xticks(K_VALUES)
    plt.ylim(0, 1.05)
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    mean_results, midpoint_results = run_experiments()

    print("Recovery accuracy:")
    print("K\tMean\t\tMidpoint")

    for i, K in enumerate(K_VALUES):
        print(f"{K}\t" f"{mean_results[i]:.4f}\t\t" f"{midpoint_results[i]:.4f}")

    plot_results(mean_results, midpoint_results)

### 3

def sign_rejection(A, s, mu, rng):
    attempts = 0

    while True:
        attempts += 1
        y = rng.integers(-B, B + 1, size=N, dtype=np.int64)
        w = (A @ y) % Q
        c = hash_challenge(w, mu)
        z = y + c * s

        if np.all(np.abs(z) <= B - ETA):
            return (z, c), attempts


def generate_rejection_dataset(A, s, K, rng):
    signatures = []
    before = []
    after = []

    attempts = 0

    while len(signatures) < K:
        y = rng.integers(-B, B + 1, size=N, dtype=np.int64)

        message = f"Message number {attempts}"

        w = (A @ y) % Q
        c = hash_challenge(w, message)
        z = y + c * s

        attempts += 1
        before.append(z.copy())

        if np.all(np.abs(z) <= B - ETA):
            signatures.append((z.copy(), c))
            after.append(z.copy())

    return (signatures, np.array(before), np.array(after), attempts)


def plot_distributions(before, after):
    fig, axes = plt.subplots(2, 4, figsize=(16, 7))
    bins = np.arange(-21.5, 22.5, 1)

    for j, ax in enumerate(axes.flat):
        ax.hist(before[:, j], bins=bins, density=True, alpha=0.55, label="Before rejection")
        ax.hist(after[:, j], bins=bins, density=True, alpha=0.55, label="After rejection")
        ax.set_title(f"Coordinate {j}")
        ax.set_xlabel("Value")
        ax.set_ylabel("Frequency")
        ax.grid(alpha=0.2)

    axes[0, 0].legend()
    fig.suptitle("Coordinate distributions before and after rejection sampling")
    plt.tight_layout()
    plt.show()

def run_rejection_experiment():
    rng = np.random.default_rng(2026)

    A = rng.integers(0, Q, size=(M, N), dtype=np.int64)
    s = rng.integers(-ETA, ETA + 1, size=N, dtype=np.int64)
    t = (A @ s) % Q
    K = 5000

    signatures, before, after, attempts = (generate_rejection_dataset(A, s, K, rng))

    empirical = K / attempts
    theoretical = (35 / 41) ** N

    print("Acceptance probability:")
    print(f"Empirical:   {empirical:.4%}")
    print(f"Theoretical: {theoretical:.4%}")
    print(f"Total attempts: {attempts}")

    plot_distributions(before, after)
    values = np.array([c * z for z, c in signatures])

    mean_raw = np.mean(values, axis=0)
    mean_estimate = np.floor(mean_raw).astype(np.int64)
    midpoint_estimate = recover_midpoint(signatures)

    print("\nOriginal secret:")
    print(s)
    print("\nMean estimator (raw):")
    print(mean_raw)
    print("\nMean estimator (floor):")
    print(mean_estimate)
    print("\nMidpoint estimator:")
    print(midpoint_estimate)
    print("\nDistance from zero:")
    print("Mean:", np.linalg.norm(mean_raw))
    print("Midpoint:", np.linalg.norm(midpoint_estimate))
    print("\nDistance from secret:")
    print("Mean:", np.linalg.norm(mean_raw - s))
    print("Midpoint:", np.linalg.norm(midpoint_estimate - s))
    print("\nMidpoint recovered zero:",
          np.all(midpoint_estimate == 0))
    print("Accepted signatures satisfy the bound:",
          np.all(np.abs(after) <= B - ETA))

    valid = all(
        verify(A, t, f"Message number {i}", signature)
        for i, signature in enumerate(signatures)
    )

    print("All accepted signatures verify:", valid)

if __name__ == "__main__":
    run_rejection_experiment()

### 4

def recover_secret_from_reused_mask(signature1, signature2):
    z1, c1 = signature1
    z2, c2 = signature2

    if c1 == c2:
        raise ValueError("Challenges must be different")

    return (z1 - z2) // (c1 - c2)

def sign_with_mask(A, s, mu, y):
    w = (A @ y) % Q
    c = hash_challenge(w, mu)
    z = y + c * s

    return z, c

def demonstrate_recovery():
    rng = np.random.default_rng(202)

    A = rng.integers(0, Q, size=(M, N), dtype=np.int64)
    s = rng.integers(-ETA, ETA + 1, size=N, dtype=np.int64)
    y = rng.integers(-B, B + 1, size=N, dtype=np.int64)

    signature1 = sign_with_mask(A, s, "Message 1", y)
    signature2 = sign_with_mask(A, s, "Message 2", y)

    z1, c1 = signature1
    z2, c2 = signature2

    print("Original secret:", s)
    print("Challenge 1:", c1)
    print("Challenge 2:", c2)

    if c1 == c2:
        print("Challenges are equal; recovery is not possible.")
        return

    recovered = recover_secret_from_reused_mask(signature1, signature2)

    print("Recovered secret:", recovered)
    print("Recovery successful:", np.array_equal(s, recovered))

if __name__ == "__main__":
    demonstrate_recovery()



