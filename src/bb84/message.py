import numpy as np

def text_to_bits(msg):
    return np.unpackbits(np.frombuffer(msg.encode("utf-8"), dtype=np.uint8))

def bits_to_text(bits):
    return np.packbits(bits).tobytes().decode("utf-8", errors="replace")

def encript_decript(msg_bits, key_bits):
    if len(msg_bits) > len(key_bits):
        raise ValueError("Key to short for protocol")
    return msg_bits ^ key_bits[:len(msg_bits)]