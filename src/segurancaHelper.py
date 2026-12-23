import hashlib
import os
import sys
from cryptography.fernet import Fernet
import base64


#Gera um salt aleatório e calcula a hash SHA-256 da password com o salt.
def criar_hash_password(password: str) -> tuple:
    salt = os.urandom(16).hex()
    pass_com_salt = (password + salt).encode('utf-8')
    hash_obj = hashlib.sha256(pass_com_salt)
    hash_hex = hash_obj.hexdigest()
    return hash_hex, salt


#Verifica se a password introduzida corresponde à hash armazenada.
def verificar_password(password: str, hash_armazenada: str, salt: str) -> bool:
    pass_com_salt = (password + salt).encode('utf-8')
    hash_obj = hashlib.sha256(pass_com_salt)
    return hash_obj.hexdigest() == hash_armazenada


#Deriva uma chave Fernet válida a partir da password e salt.
def _derivar_chave_fernet(password: str, salt: str) -> bytes:
    base = (password + salt).encode('utf-8')
    digest = hashlib.sha256(base).digest()
    return base64.urlsafe_b64encode(digest)


#Cifra um texto limpo usando cifragem simétrica Fernet.
def cifrar_texto(texto: str, password: str, salt: str) -> str:
    chave = _derivar_chave_fernet(password, salt)
    f = Fernet(chave)
    token = f.encrypt(texto.encode('utf-8'))
    return token.decode('utf-8')


#Decifra um texto cifrado usando a password e salt.
def decifrar_texto(token_cifrado: str, password: str, salt: str) -> str:
    chave = _derivar_chave_fernet(password, salt)
    f = Fernet(chave)
    texto_claro = f.decrypt(token_cifrado.encode('utf-8'))
    return texto_claro.decode('utf-8')


#Cifra o texto obtendo o salt diretamente do dicionário do utilizador.
def cifrar_para_utilizador(texto: str, password: str, utilizador_dict: dict) -> str:
    salt = utilizador_dict["salt"]
    return cifrar_texto(texto, password, salt)


def decifrar_para_utilizador(token_cifrado: str, password: str, utilizador_dict: dict) -> str:
    """Decifra o texto obtendo o salt diretamente do dicionário do utilizador."""
    salt = utilizador_dict["salt"]
    return decifrar_texto(token_cifrado, password, salt)


#Pede uma password na consola mascarando os carateres com asteriscos (*) em tempo real.
def pedir_password_com_asteriscos(mensagem: str = "Password: ") -> str:
    print(mensagem, end="", flush=True)
    password = []
    try:
        import msvcrt
        while True:
            tecla = msvcrt.getch()
            # Se carregar no Enter
            if tecla in (b'\r', b'\n'):
                print()
                break
            # Se carregar no Backspace para apagar - Regex
            elif tecla in (b'\x08', b'\x7f'):
                if len(password) > 0:
                    password.pop()
                    sys.stdout.write('\b \b')
                    sys.stdout.flush()
            else:
                try:
                    caracter = tecla.decode('utf-8')
                    password.append(caracter)
                    #asteriscos ou pontinhos
                    # sys.stdout.write('*')
                    sys.stdout.write('•')
                    sys.stdout.flush()
                except:
                    pass
    except ImportError:
        # Fallback para sistemas non-Windows (Linux nativo sem msvcrt)
        import getpass
        return getpass.getpass(mensagem)
    return "".join(password)
