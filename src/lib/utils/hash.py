from Crypto.Hash import keccak

def hash_string(str):
    k = keccak.new(digest_bits=256)
    k.update(str.encode())
    digest = k.hexdigest()

    return digest
