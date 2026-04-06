import socket
import threading
import os

PORT = 5555

def self_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    ip = s.getsockname()[0]
    s.close()
    return ip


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

    

def recv(sock, peer_name):
    while True:
        try:
            data = sock.recv(4096)
            if not data:
                print("Peer has disconnected")
                os._exit(0)
            print(f"\r{peer_name}: {data.decode()}")
            print("> ", end="", flush=True)
        except OSError:
            os._exit(0)
     


def send(sock):
    try:
        while True:
            msg = input("> ")
            sock.sendall(msg.encode())
    except KeyboardInterrupt:
        print("Exiting...")
        sock.close()
    except OSError:
        print("Connection Lost, exiting...")
        exit()

print("Welcome to O Chat Rooms, the most local way of chatting. ")
ip = self_ip()
print(f"Your local host ip is: {ip}. Feel free to share this with your peer so they can connect with you. ")

name = input("Enter the username you would like to display as: ")
peer_ip = input("Enter peer IP (or press enter to wait if you are awaitng a connection): ")

sock = connect(peer_ip)

if sock is None:
    exit()

sock.sendall(name.encode())
peer_name = sock.recv(4096).decode()
print(f"Connected! Now chatting with {peer_name}")

t = threading.Thread(target=recv, args=(sock, peer_name))
t.daemon = True
t.start()

send(sock)

