# BB84 Quantum Key Distribution ESE4301 Final Project
Author: Owen Nieuwenhuizen

## Introduction
This project delves into the BB84 Quantum Key Distribution (QKD) protocol. We will begin by going through 
an ideal version of BB84 and compare Quantum Bit Error Rate (QBER) with and without eavesdropping. 
Next we will use our quantum key with One-Time Pad (OTP) encryption/decryption to send a secure message. 
Once we have covered the basics, we will delve into critical real world complexities and simulate their 
effects. Finally, basic implementations of noise compensation and error correction will be explored.

## Run Instructions
Once this repo is on your local machine or in an executable environment, run *setup.ps1* inside of the 
root directory. This will create your python virtual environment and install all dependencies. Simulation 
files are kept in */sims*. All source files are in */src/bb84*. You can find all results within the 
*/results* directory. Automated tests are in */tests/test_protocol*. This is integrated with my CI/CD 
framework. To run the automated tests, use *python -m pytest*.

## BB84 and One-Time Pad
Classical key distribution techniques are susceptible to copy attacks, where an eavesdropper can intercept 
the signal sent, and send an exact copy of the signal while maintaining a fully intact version for 
themselves. For example, receiving and rebroadcasting an intercepted RF signal, or tapping the voltage 
transferred over a line. If the eavesdropper can obtain the key, and discovers the decryption procedure, 
the eavesdropper can uncover the secret information without notifying the sending and receiving parties. 
This is the problem that the BB84 protocol offers a solution for using QKD.

We will consider three actors when discussing these protocols. Alice is our transmitting actor, in charge 
of initiating BB84 and sending the message. Bob is our receiving actor, who recovers the key and decrypts 
the message sent by Alice. Eve is the eavesdropper, whose goal is to obtain the message Alice wants to send 
to Bob, ideally without being discovered. 

We will assume that Eve only uses intercept-resend attacks. Only single photons are sent for BB84. All classical 
communications between Alice and Bob use an authenticated classical channel.

### The BB84 Protocol
The version of the BB84 protocol we will focus on uses polarization to securely send the key. Alice begins 
by generating a random string of bits along with a random string of bases. Bits naturally are either 0 or 1 
and are associated with a quantum state. The basis chosen decides which polarization the quantum bit, qubit, 
will be sent in. Qubits are either sent in the Z or X basis. Bits selected to be in the Z basis are placed 
in the horizontal, \|0⟩, state with a value of 0 and in the vertical, \|1⟩, state for a value of 1. Bits in 
the X basis are placed with a polarization of 45°, \|+⟩, with a value of 0 and -45°, \|-⟩, for a value of 1. 
In */src/bb84/protocol.py*, you can see this process simulated in the *encode* function. Qiskit is used to 
perform quantum actions. The H gate is used to map Z states to X states. The X gate is 
used to transform the polarization by 90°. The qc.barrier() command does not perform any transformations, 
but instead serves as a line blocking optimizations across it.
<div align="center">

| Bit | Basis   | State | Polarization angle |
|:---:|:-------:|:-----:|:------------------:|
| 0   | Z (+)   | \|0⟩  | 0° (horizontal)    |
| 1   | Z (+)   | \|1⟩  | 90° (vertical)     |
| 0   | X (×)   | \|+⟩  | +45° (diagonal)    |
| 1   | X (×)   | \|−⟩  | −45° (anti-diagonal) |

</div>

This can be visualized with the 4 qubit example below.

<p align="center"><img src="sims/images/circuit_bb84.png" alt="Ideal BB84 Circuit" width="40%"></p>

Alice sends the resulting qubits to Bob. Bob chooses bases randomly and measures the qubit with that basis. 
This can be seen in *protocol.py*’s *measure* function. H is its own inverse, so it rotates the X basis back onto Z for measurement. 
Measuring a qubit causes it to collapse to one of the measurement basis states.

Bob and Alice compare their selected bases and throw out all bits where their respective bases did not 
match. They compare bases as this does not give up secret information to Eve as there is still a 50% chance
of the bit being a 0 or 1. If the bases match, then in an ideal world, the bits also must match 
(we will cover this in depth in the QBER section). 

With the remaining bits, a fraction are revealed and compared between Alice and Bob to obtain the quantum bit error rate. 
The remaining bits make up the shared key.

### No cloning theorem
As previously stated, BB84 solves the problem of undetectable eavesdropping by using QKD. This solution is a 
direct application of the no cloning theorem. Essentially, this theorem states that there is no unitary 
operator, or mathematical means of creating a copy of any unknown qubit. As a result, there is no way for 
Eve to perform the same undetectable receive and transmit copy procedure possible with classical key 
distribution protocols.

We will prove this by contradiction. What Eve would need to be able to do is use a single unitary operator 
on a data holding qubit and a blank slate qubit to transform the blank slate qubit to match the state of 
the data holding qubit.

```math
\begin{gathered}
U\text{|}\phi\rangle\text{|}0\rangle = \text{|}\phi\rangle\text{|}\phi\rangle \\
U(a\text{|}0\rangle+b\text{|}1\rangle)\text{|}0\rangle = (a\text{|}0\rangle+b\text{|}1\rangle)(a\text{|}0\rangle+b\text{|}1\rangle) \\
(a\text{|}0\rangle+b\text{|}1\rangle)(a\text{|}0\rangle+b\text{|}1\rangle) = a^2\text{|}0\rangle\text{|}0\rangle + ab\text{|}0\rangle\text{|}1\rangle + ba\text{|}1\rangle\text{|}0\rangle + b^2\text{|}1\rangle\text{|}1\rangle \\
U(a\text{|}0\rangle+b\text{|}1\rangle)\text{|}0\rangle = Ua\text{|}0\rangle\text{|}0\rangle+Ub\text{|}1\rangle\text{|}0\rangle = a\text{|}0\rangle\text{|}0\rangle + b\text{|}1\rangle\text{|}1\rangle \\
a\text{|}0\rangle\text{|}0\rangle + b\text{|}1\rangle\text{|}1\rangle \neq a^2\text{|}0\rangle\text{|}0\rangle + ab\text{|}0\rangle\text{|}1\rangle + ba\text{|}1\rangle\text{|}0\rangle + b^2\text{|}1\rangle\text{|}1\rangle
\end{gathered}
```

As such, no $U$ can exist such that it acts as a perfect quantum state copier.

### Quantum Bit Error Rate (QBER)
The quantum bit error rate, or QBER, is a means of measuring the error rate of the bits after they have been 
measured. Specifically, $QBER = (a_(samp) \neq b_(samp))/samp_(bits)$, where $a_(samp)$ are the sampled bits in Alice's key, 
$b_(samp)$ are the associated sampled bits in Bob's key, and $samp_(bits)$ is the total number of bits compared. We use Alice's bits 
as the arbiter of whether a bit is correct or not as the original source.

If Bob's basis matches Alice's basis for a bit, then the chance that their bits match follows Born's rule and the linear algebra laws for 
orthogonal basis.

```math
\begin{gathered}
P(\text{|}0\rangle\:\text{|}\:\text{|}0\rangle) = |\langle0\text{|}0\rangle|^2 = 1; P(\text{|}1\rangle\:\text{|}\:\text{|}0\rangle) = |\langle1\text{|}0\rangle|^2 = 0 \\
P(\text{|}+\rangle\:\text{|}\:\text{|}+\rangle) = |\langle+\text{|}+\rangle|^2 = 1; P(\text{|}-\rangle\:\text{|}\:\text{|}+\rangle) = |\langle-\text{|}+\rangle|^2 = 0
\end{gathered}
```

This however is not the case if the wrong basis is chosen for measurement.

```math
\begin{gathered}
\text{|}+\rangle = (\text{|}0\rangle + \text{|}1\rangle)/\sqrt{2}; \text{|}-\rangle = (\text{|}0\rangle - \text{|}1\rangle)/\sqrt{2} \\
P(\text{|}0\rangle\:\text{|}\:\text{|}+\rangle) = |\langle0\text{|}+\rangle|^2 = |(\langle0\text{|}0\rangle + \langle0\text{|}1\rangle)/\sqrt{2}|^2 = |1/\sqrt{2}|^2 = 1/2
\end{gathered}
```

This same logic applies in all other similar cases. This means that if the bases do not match, there is a 50% chance of error, ie a coin flip.

It is this result that makes Eve discoverable. Each time Eve reads a bit, she has a 50% chance of choosing the wrong basis. She then sends that 
qubit in her chosen basis to Bob. For the times that Bob's basis matches Alice's and the qubit came from Eve, there is a 50% chance that all 3 
bases match, in which case the bits will match. However, if Eve's basis does not match, Bob is measuring in a basis that does not match Eve's 
and thus will get either a 0 or 1 with 50% probability. This means that for each intercepted bit, there is a $50%*0% + 50%*50% = 25%$ chance 
of error. As QBER is just average error per bit, if Eve intercepts all qubits, QBER will be approximately 25%.

<p align="center"><img src="images/Eve_QBER.png" alt="Eve's Effect on QBER" width="60%"></p>

This can be seen through the first and second simulations. Simulation 1, located in */sims/01_ideal* shows that with no interceptions from Eve, 
the QBER is 0 for an ideal system. Simulation 2, in */sims/02_eve* shows that with all qubits intercepted by Eve, the QBER is approximately 
0.25. 

To visualize this process, refer to the 4 qubit example below.

<p align="center"><img src="sims/images/circuit_eve.png" alt="Eve Circuit" width="60%"></p>

This means that we can set a QBER threshold, such that if QBER is higher than the threshold, Eve is determined to be listening, and 
the transmission is terminated, restarting the process. Eve does not need to intercept all of the bits as a partial key could provide enough 
information to recover the message post decryption, so I have set my threshold to the standard threshold of 0.11. This value comes from 
privacy amplification's ability to remove Eve's information.

<p align="center"><img src="results/02_eve/qber_vs_eve.png" alt="Eve Intercepts VS QBER" width="60%"></p>

### One Time Pad (OTP)
One time pad is a simple encryption/decryption protocol. It uses a key that is as least as long as the message being sent. The message 
is xored bitwise with the key, creating the cipher. Alice transmits the cipher to Bob. Bob decodes the message by xoring the cipher with 
the key. Since each bit of the key is independent of all others, and the key is independent of the cipher, 
the cipher's bits are all independent of one another, making any attempt to decrypt the cipher without the key no better than a coin flip at 
each bit. The chance of uncovering the message without the key is thus $0.5^n$ with $n$ being the length of the message. This places the 
primary security risk on the key. As such, we use BB84 for key distribution and OTP for encryption. The process for using BB84 with OTP is 
simulated in */sims/05_message*.

It is important to note that a key must never be reused. Once the key is used, it is thrown out and a new key is generated. If a message is 
discovered, the message xored with the known cipher provides the key. If this key is reused, all messages using the key 
are decipherable. Furthermore, the first message cipher xored with the second message cipher equals the first message xored with the 
second message. As a result, information leakage on any message can be used with leaked information on all other messages to recover significant portions of 
each message.

## Polarization Noise with BB84
Up to this point we have covered the ideal case of BB84, however several extraneous factors increase QBER when implemented with real hardware. 
It is our job to ensure that these added sources of noise do not work to hide Eve. For our polarization based encoding protocol, a significant  
source of noise is polarization drift. 

The fiber used to transmit the photons is not perfectly round or stress free, so light polarized along slightly different axes travels at 
different speeds. It is this speed difference that rotates the polarization of the photon. Three different sources of polarization drift are 
explored and simulated with */src/bb84/channel.py*.

**Offset**
>The offset degree represents the fixed misalignment of the system. This misalignment can be caused by factors such as slight orientation differences 
between Alice and Bob's polarizers, fixed stress on fiber due to installation, and any offset caused by other stationary components in the 
system. This offset is modelled as a fixed polarization shift on each of the qubits over the fiber before reaching Bob's polarizer.

**Jitter**
>Jitter is fast and random polarization drift on each bit due to small variations in Alice's polarizer output, physical vibrations in the 
environment, and photon wavelength dependence. This is modelled as a random rotation angle applied to each qubit sampled from a normal distribution 
with mean of 0 and configurable standard deviation. 

**Walk**
>Walk is a slow, random polarization drift due to thermal changes or slow changing physical changes, like sag, in the fiber cable. This is 
modelled as a random walk with a normal distribution similar to that of jitter, but with a much smaller standard deviation. This means that 
the drift accumulates over time.

All three polarization drift contributions get added up for each qubit and are applied using a simulated rotation gate. Two separate sets of 
drift angles are created off of the same offset and distributions. One set is applied to the y axis, representing linear polarization drift. 
The other is applied to the z axis, which delays vertical with respect to horizontal polarizations. X axis rotations can be built from a 
combination of y and z axis rotations, so x rotations are not included to eliminate unnecessary redundancy.

We can visualize this with the below 4 qubit example.

<p align="center"><img src="sims/images/circuit_drift.png" alt="Polarization Drift Circuit" width="60%"></p>

The effects of this polarization drift can be seen in */sims/03_drift*. Under typical conditions, set in the sims *config.yaml*, the 
resulting QBER without interceptions from Eve is 0.042 when sending 1000 qubits, as compared to the QBER of 0 in the ideal case.
When sending 50,000 qubits, the QBER climbs to 0.223, which is above the detection threshold, resulting in a false detection of Eve. 
This increase in QBER based on number of qubits sent is largely due to walk drift. These results justify the need for polarization 
compensation prior to Bob state measurement to drop QBER below threshold as well as bit error correction post measurement to ensure the 
keys are perfectly match.

## Compensation, Error Correction, and Privacy Amplification
As discussed in the previous section, compensation and error correction are necessary components for secret message transmission using 
BB84 and OTP on a real world system. There are two problems we need to solve. The first is reducing the QBER contribution of polarization drift 
prior to Bob qubit measurement without hiding Eve interception introduced errors. The second is ensuring all bit errors are corrected in the 
final key prior to message decryption, without giving up information on the final key to Eve. Compensation solves the first problem and 
error correction paired with privacy amplification solves the second.

### Polarization Drift Compensation
Alice begins by splitting up the original key bits into blocks. For each block, Alice sends reference photons whose bases are agreed upon by 
Alice and Bob in advance. They travel along the same fiber as the key bits, so they get the same rotation. Bob keeps estimated correction 
angles for y and x axis polarizations, initialized to 0. Bob applies his current correction angles to the reference photons as an inverse 
operation to the polarization drift. For example, if the fiber adds an 8° rotation, compensation aims to add a -8° rotation on the same axis. 
The reference photons are measured by Bob in the basis of equal probability. If Alice sent in Z, Bob measures in X. If Alice sent in X, Bob
measures in Y. The goal is to have the expectation that there is an equal probability of getting a 0 or a 1. The proportion of 0 value bits 
are measured, split by the originating basis. If 50% of the bits are 0, then this means that the compensation angles properly align the 
photons. If, for example, there are more 0s than 1s, then this signifies that there is a higher probability of getting a 0, revealing that 
the polarization is favored more closely towards collapsing into the base state. An update to the running compensation angles estimate 
is made, moving the angles of compensation by $0.5*arcsin(2*p - 1)$, such that p is the proportion of 0s for each originating basis. 
The compensation angles are finally inversely applied to the key qubits prior to measurement.

We can visualize this process with the below 4 qubit example.

<p align="center"><img src="sims/images/circuit_compensation.png" alt="Ideal BB84 Circuit" width="60%"></p>

Compensation only works for slow or constant drift. As such, it cannot correct jitter, but it is efficient at correcting both offset drift as 
well as walk drift. As seen in */sims/05_message*, QBER when 50,000 key qubits are sent with compensation is 0.02, which is below the 
threshold of 0.11. This is compared to a QBER of 0.233 when 50,000 key qubits are sent without compensation, leading to a false Eve detection. 
In the ideal Eve detection analysis, it was found that Eve is reliably detectable when intercepting 60% of qubits. With polarization drift, 
compensation, and Eve intercepting 60% of qubits, the QBER is 0.16, meaning Eve is detectable with compensation.

### Error Correction
While compensation shows to significantly improve QBER, it does not ensure that Bob's key bits perfectly match Alice's. Without a perfect match, 
the message will not be perfectly decrypted for OTP. Error correction is used to solve this problem. In the cascade version of error 
correction that I have implemented in */src/bb84/error_correction.py*, the indices of the key's bits are shuffled and split into blocks. 
Alice sums the bits in each block and sends Bob the mod 2 of the sum. This leaks only the equivalent of a single bit of data, and tells Bob 
if there should be an even or odd amount of 1s in the block. Bob performs the same procedure for each of his blocks. If the mods match, then 
no error is detected. If they do not match, an error is detected and the block is searched using binary search to find and flip the bit. Each 
block resulting from a binary split has the same sum and mod operation performed on it. It is important to note that the sum and mod operation 
only reveals odd numbers of errors. If an even number of errors are present in a block, no error will be detected. As such, once all detected 
errors are corrected, the indices get shuffled once again in order to separate the pairs of errors and the procedure repeats.

As seen in */sims/04_correction*, with a non zero QBER of 0.08, error correction is able to completely correct all errors in this run, 
resulting in matching keys for Alice and Bob.

### Privacy Amplification
While error correction effectively flips all errors, each sum mod 2 operation leaks the equivalent of a bit of data to Eve. Furthermore, 
Eve is able to intercept a significant portion of qubits before becoming detectable. Privacy amplification works to shorten and re-randomize 
Alice and Bob's shared key such that the probability of Eve obtaining any single bit within the final key is 50%, no better than a coin flip.

In the version of privacy amplification I have implemented, we begin with shortening the key based on QBER and error correction leakage. The 
new length of the key is calculated by subtracting the number of sum mod 2 operations that occurred during error correction, $n*1-e$ such 
n is the current key length, and e is the binary entropy based on QBER, and some margin, from the original key length. If the new length is 
less than or equal to 0, the key is abandoned. This new length is used to generate a random Toeplitz matrix of size mxn, such that m is the 
new key length and n is the current key length. The Toeplitz matrix is multiplied by the current key. The result is modded by 2, providing a 
new shared key between Alice and Bob of length m. Only the Teoplitz matrix is publically sent between Alice and Bob. As a result, Eve has 
approximately no information about the key due to compression by at least what Eve could know.

This is simulated in */sims/05_message*. With compensation, error correction, and privacy amplification, Bob is able to obtain a matching key 
with Alice and fully decrypt the message. Eve's bits agree with Bob and Alice's 50.1% of the time and, as such, gets a random string of 
characters. This demonstrates a non-ideal version of BB84 with OTP successful, secret message sharing between Alice and Bob.

## Next Steps
Through this project's simulations, it is shown that a message transmission can be made securely under this model using BB84 for QKD and OTP for 
encryption/decryption. Real world effects were simulated in the form of polarization drift. Compensation was used to correct much of the 
polarization drift. Cascade error correction was used to correct bit flips in the key. Finally, privacy amplification was used to ensure 
minimum information leakage. A message is shown to be sent and received securely without leaking the message to eavesdroppers. If taking 
this project further, it would be interesting to add the effects of dark counts to the channel simulation. It would also be interesting to 
simulate the effects of key reusage with respect to Eve's ability to uncover the message over time. While it likely would not have much effect 
on the simulation output, it may also be interesting to use IBM Quantum hardware via Qiskit Runtime to run the simulations on an actual quantum computer.

## Get in Contact
If you have any questions with respect to this project or repository, please reach out at my email, n.owen@wustl.edu.

## AI Usage
Claude was used primarily in plot generation, and validation of my ideas and implementations. AI usage outside of plot generation was minimal 
and for the purpose of information acquisition when learning new concepts, and double checking my work to ensure correctness.

## Sources
[1] K. Peti, "Building a Quantum Key Distribution System with Qiskit: A Hands-On Guide to BB84," Medium, Feb. 11, 2025. Accessed: Dec. 9, 2026. [Online]. Available: https://medium.com/@kejvikejvi/building-a-quantum-key-distribution-system-with-qiskit-a-hands-on-guide-to-bb84-7cc49ab72baa

[2] "Experimental Analysis on the BB84 Quantum Key Distribution Protocol Using Qiskit and IBM Quantum Hardware," Code Ocean, ver. 1. Accessed: Dec. 9, 2026. [Online]. Available: https://codeocean.com/capsule/8352553/tree/v1

[3] IBM Quantum, "Quantum Key Distribution," IBM Quantum Learning, Qiskit in Classrooms module. Accessed: Dec. 9, 2026. [Online]. Available: https://quantum.cloud.ibm.com/learning/en/modules/computer-science/quantum-key-distribution