import socket
import threading
import os
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


PORT = 5555

def self_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    ip = s.getsockname()[0]
    s.close()
    return ip

def recv_exact(sock, n):
    data = b""
    while len(data) < n:
        chunck = sock.recv(n - len(data))
        if not chunck:
            raise ConnectionError("Connection closed during key exchange")
        data += chunck
    return data

def ecdh(sock):

    private_key = X25519PrivateKey.generate()
    publickey_bytes = private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)

    sock.sendall(publickey_bytes)
    peer_public_bytes = recv_exact(sock, 32)

    peer_public_key = X25519PublicKey.from_public_bytes(peer_public_bytes)
    shared_sec = private_key.exchange(peer_public_key)

    aes_key = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"chatroom"
    ).derive(shared_sec)

    return aes_key

def encyrpt(key, plaintext):
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext.encode(), None)
    return nonce + ciphertext

def decrypt(key, data):
    nonce, ciphertext = data[:12], data[12:]
    return AESGCM(key).decrypt(nonce, ciphertext, None).decode()

def send_framed(sock, data):
    sock.sendall(len(data).to_bytes(4, "big") + data)

def recv_framed(sock):
    length = int.from_bytes(recv_exact(sock, 4), "big")
    return recv_exact(sock, length)
   


def connect(peer_ip):
    
    if peer_ip:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((peer_ip, PORT))
            return sock
        except ConnectionRefusedError:
            print("Could not connect, is your peer running the script?")
            exit()
    
    else:
        try:
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("0.0.0.0", PORT))
            server.listen(1)
            print("Waiting for connection from peer...")
            sock, addr = server.accept()
            print(f"Connected to {addr[0]}")
            return sock
        except KeyboardInterrupt:
            print("Exiting...")

    

def recv(sock, peer_name, key):
    while True:
        try:
            data = recv_framed(sock)
            if not data:
                print("Peer has disconnected")
                os._exit(0)
            message = decrypt(key, data)
            print(f"\r{peer_name}: {message}")
            print("> ", end="", flush=True)
        except OSError:
            os._exit(0)
     


def send(sock, key):
    try:
        while True:
            msg = input("> ")
            send_framed(sock, encyrpt(key, msg))
    except KeyboardInterrupt:
        print("Exiting...")
        sock.close()
    except OSError:
        print("Connection lost, exiting...")
        exit()

print("Welcome to O Chat Rooms, the most local way of chatting. ")
ip = self_ip()
print(f"Your local host ip is: {ip}. Feel free to share this with your peer so they can connect with you. ")

name = input("Enter the username you would like to display as: ")
peer_ip = input("Enter peer IP (or press enter to wait if you are awaitng a connection): ")

sock = connect(peer_ip)

if sock is None:
    exit()

print("Performing key exchange...")
key = ecdh(sock)
print("Encryption established")

if peer_ip:
    send_framed(sock, encyrpt(key, name))
    peer_name = decrypt(key, recv_framed(sock))
else:
    peer_name = decrypt(key, recv_framed(sock))
    send_framed(sock, encyrpt(key, name))

print(f"Connected! Now chatting with {peer_name}")

t = threading.Thread(target=recv, args=(sock, peer_name, key))
t.daemon = True
t.start()

send(sock, key)
