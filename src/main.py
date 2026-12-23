import json
import os
import shutil
import string
import sys
import time

#Se faltar um módulo o programa avisa em vez de crashar.
try:
    from segurancaHelper import (
        criar_hash_password,
        verificar_password,
        cifrar_para_utilizador,
        decifrar_para_utilizador,
        pedir_password_com_asteriscos,
    )
    from gestorThreads import TemporizadorBloqueio, limpar_ecra
    from nota import Nota
    from utilizador import Utilizador
except ImportError as erro:
    print(f"[ERRO] Não foi possível carregar um módulo necessário: {erro}")
    print("       Confirme que os ficheiros estão todos na pasta src/ e execute:")
    print("       python -m pip install cryptography")
    sys.exit(1)


#Constantes
PASTA_SRC = os.path.dirname(os.path.abspath(__file__))
PASTA_DADOS = os.path.join(os.path.dirname(PASTA_SRC), "data")
FICHEIRO_COFRE = os.path.join(PASTA_DADOS, "cofre.json")

MAX_TENTATIVAS = 3
SEGUNDOS_BLOQUEIO = 30

MIN_USERNAME, MAX_USERNAME = 3, 20
MIN_PASSWORD, MAX_PASSWORD = 8, 64
MAX_TITULO = 50
MAX_CONTEUDO = 500
CARACTERES_USERNAME = string.ascii_letters + string.digits + "_.-"

LINHA_DUPLA = "=" * 40
LINHA_SIMPLES = "-" * 40

#Estado do login partilhado
estadoLogin = {"falhas": 0, "fimBloqueio": 0.0}


#Inputs

def lerTexto(mensagem: str, maximo: int):
    #Lê uma linha de texto e devolve None se a leitura for interrompida.
    while True:
        try:
            texto = input(mensagem)
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        except Exception:
            print("[ERRO] Não foi possível ler a entrada. Tente novamente.")
            continue

        texto = texto.strip()
        if len(texto) > maximo:
            print(f"[ERRO] Entrada demasiado longa (máximo: {maximo} caracteres).")
        elif not texto.isprintable():
            print("[ERRO] A entrada contém caracteres não permitidos.")
        else:
            return texto


def lerPassword(mensagem: str):
    try:
        password = pedir_password_com_asteriscos(mensagem)
    except (EOFError, KeyboardInterrupt):
        print()
        return None
    except Exception:
        print("\n[ERRO] Não foi possível ler a password.")
        return None

    #Evitar o Ctrl C no Windows. O programa continuava a funcionar mas assim evita que o 
    #Ctrl C fique dentro da palavra passe e conte como tentativa falhada
    if not isinstance(password, str) or "\x03" in password:
        print()
        return None
    return password


def pausa():
    try:
        input("\nPrima ENTER para continuar...")
    except (EOFError, KeyboardInterrupt):
        print()
    except Exception:
        pass


def limparEcra():
    try:
        limpar_ecra()
    except Exception:
        print("\n" * 2)


def mostrarCabecalho():
    limparEcra()
    print(LINHA_DUPLA)
    print("      PYVAULT: COFRE DIGITAL CLI")
    print(LINHA_DUPLA)


#Validações

def validarUsername(username: str) -> str:
    if len(username) < MIN_USERNAME or len(username) > MAX_USERNAME:
        return f"O username deve ter entre {MIN_USERNAME} e {MAX_USERNAME} caracteres."
    for caracter in username:
        if caracter not in CARACTERES_USERNAME:
            return "O username só pode ter letras sem acentos, dígitos, '_', '.' e '-'."
    return ""


def validarPassword(password: str) -> str:
    if len(password) < MIN_PASSWORD or len(password) > MAX_PASSWORD:
        return f"A password deve ter entre {MIN_PASSWORD} e {MAX_PASSWORD} caracteres."
    if not password.isprintable():
        return "A password contém caracteres não permitidos."
    temLetra = False
    temDigito = False
    for caracter in password:
        if caracter.isalpha():
            temLetra = True
        elif caracter.isdigit():
            temDigito = True
    if not temLetra or not temDigito:
        return "A password deve ter pelo menos uma letra e um dígito."
    return ""


#Leitura e gravação do cofre

def estruturaBase() -> dict:
    return {"utilizadores": {}}


def carregarDados() -> dict:
    #Se o cofre não existir começa com um cofre vazio em vez de dar erro
    if not os.path.isfile(FICHEIRO_COFRE):
        return estruturaBase()

    try:
        with open(FICHEIRO_COFRE, "r", encoding="utf-8") as ficheiro:
            dados = json.load(ficheiro)
        if not isinstance(dados, dict) or not isinstance(dados.get("utilizadores"), dict):
            raise ValueError("estrutura inesperada")
        return dados
    except (OSError, ValueError, RecursionError):
    #O json.JSONDecodeError e UnicodeDecodeError são subclasses de ValueError por isso já estão previstos
        print("[AVISO] O ficheiro cofre.json está vazio ou corrompido.")
        try:
            if os.path.getsize(FICHEIRO_COFRE) > 0:
                shutil.copy2(FICHEIRO_COFRE, FICHEIRO_COFRE + ".corrompido")
                print("        Foi guardada uma cópia em data/cofre.json.corrompido.")
        except OSError:
            pass
        print("        O programa vai arrancar com um cofre vazio.")
        pausa()
        return estruturaBase()

#Gravar os dados no cofre
def guardarDados(dados: dict) -> bool:
    
    temporario = FICHEIRO_COFRE + ".tmp"
    try:
        os.makedirs(PASTA_DADOS, exist_ok=True)
        with open(temporario, "w", encoding="utf-8") as ficheiro:
            json.dump(dados, ficheiro, indent=4, ensure_ascii=False)
        os.replace(temporario, FICHEIRO_COFRE)
        return True
    except (OSError, TypeError, ValueError) as erro:
        print(f"[ERRO] Não foi possível gravar o cofre: {erro}")
        try:
            if os.path.exists(temporario):
                os.remove(temporario)
        except OSError:
            pass
        return False


#Registo

def registarUtilizador(dados: dict) -> bool:
    print("\n--- REGISTO DE UTILIZADOR ---")
    print("(deixe o username vazio para cancelar)\n")

    username = lerTexto("Novo username: ", MAX_USERNAME)
    if not username:
        print("[INFO] Registo cancelado.")
        return False
    username = username.lower()

    erro = validarUsername(username)
    if erro != "":
        print(f"[ERRO] {erro}")
        return False
    if username in dados["utilizadores"]:
        print("[ERRO] Esse username já se encontra registado.")
        return False

    print(f"(password: {MIN_PASSWORD} a {MAX_PASSWORD} caracteres, com letras e dígitos)")
    password = lerPassword("Password: ")
    if password is None:
        print("[INFO] Registo cancelado.")
        return False
    erro = validarPassword(password)
    if erro != "":
        print(f"[ERRO] {erro}")
        return False

    confirmacao = lerPassword("Confirme a password: ")
    if confirmacao is None:
        print("[INFO] Registo cancelado.")
        return False
    if confirmacao != password:
        print("[ERRO] As passwords não coincidem.")
        return False

    try:
        hashPassword, salt = criar_hash_password(password)
        utilizador = Utilizador(username, hashPassword, salt)
    except Exception as erro:
        print(f"[ERRO] Não foi possível criar a conta: {erro}")
        return False

    dados["utilizadores"][username] = utilizador.to_dict()
    if not guardarDados(dados):
        del dados["utilizadores"][username]   #Retira o utilizador do dicionário
        return False

    print(f"[OK] Utilizador '{username}' registado com sucesso.")
    return True


#Autenticação

def segundosRestantes() -> int:
    restantes = int(estadoLogin["fimBloqueio"] - time.time()) + 1
    return max(restantes, 1)


def autenticarUtilizador(dados: dict, bloqueio):
    
    print("\n--- INICIAR SESSÃO ---")

    if bloqueio.esta_bloqueado():
        print(f"[AVISO] Sistema bloqueado. Tente novamente dentro de {segundosRestantes()} segundo(s).")
        return None, None

    print("(deixe o username vazio para cancelar)\n")
    username = lerTexto("Username: ", MAX_USERNAME)
    if not username:
        print("[INFO] Login cancelado.")
        return None, None
    username = username.lower()

    password = lerPassword("Password: ")
    if password is None:
        print("[INFO] Login cancelado.")
        return None, None

    #Voltar a verificar o bloqueio
    if bloqueio.esta_bloqueado():
        print("[AVISO] Sistema bloqueado. Tente mais tarde.")
        return None, None

    valido = False
    registo = dados["utilizadores"].get(username)
    if isinstance(registo, dict) and len(password) <= MAX_PASSWORD:
        hashGuardada = registo.get("hash_password")
        salt = registo.get("salt")
        if isinstance(hashGuardada, str) and isinstance(salt, str):
            try:
                valido = verificar_password(password, hashGuardada, salt)
            except Exception:
                valido = False

    if valido:
        estadoLogin["falhas"] = 0
        print(f"[OK] Sessão iniciada. Bem-vindo(a), {username}!")
        return username, password

   
    estadoLogin["falhas"] += 1
    print("[ERRO] Credenciais inválidas.") #Mensagem mais genérica para não revelar se o username existe
    if estadoLogin["falhas"] >= MAX_TENTATIVAS:
        estadoLogin["falhas"] = 0
        estadoLogin["fimBloqueio"] = time.time() + SEGUNDOS_BLOQUEIO
        try:
            bloqueio.iniciar_bloqueio(SEGUNDOS_BLOQUEIO)
        except Exception as erro:
            print(f"[ERRO] Não foi possível iniciar o bloqueio: {erro}")
    else:
        restantes = MAX_TENTATIVAS - estadoLogin["falhas"]
        print(f"       Tentativas restantes antes do bloqueio: {restantes}")
    return None, None


#Notas

def adicionarNota(dados: dict, username: str, password: str) -> bool:
    print("\n--- CRIAR NOVA NOTA SECRETA ---")
    print("(deixe um campo vazio para cancelar)\n")

    titulo = lerTexto(f"Título (máx. {MAX_TITULO}): ", MAX_TITULO)
    if not titulo:
        print("[INFO] Criação de nota cancelada.")
        return False
    conteudo = lerTexto(f"Conteúdo (máx. {MAX_CONTEUDO}): ", MAX_CONTEUDO)
    if not conteudo:
        print("[INFO] Criação de nota cancelada.")
        return False

    registoAntigo = dados["utilizadores"].get(username)
    try:
        #Título e conteúdo são ambos cifrados antes de serem guardados
        tituloCifrado = cifrar_para_utilizador(titulo, password, registoAntigo)
        conteudoCifrado = cifrar_para_utilizador(conteudo, password, registoAntigo)
        utilizador = Utilizador.from_dict(username, registoAntigo)
        utilizador.adicionarNota(Nota(tituloCifrado, conteudoCifrado))
    except Exception as erro:
        print(f"[ERRO] Não foi possível cifrar a nota: {erro}")
        return False

    dados["utilizadores"][username] = utilizador.to_dict()
    if not guardarDados(dados):
        dados["utilizadores"][username] = registoAntigo     #Retroceder
        return False

    print("[OK] Nota cifrada e guardada no cofre.")
    return True


def listarNotas(dados: dict, username: str, password: str):
    print("\n--- AS SUAS NOTAS ---")

    registo = dados["utilizadores"].get(username)
    notasCifradas = []
    if isinstance(registo, dict) and isinstance(registo.get("notas"), list):
        notasCifradas = registo["notas"]

    if len(notasCifradas) == 0:
        print("[INFO] Ainda não tem notas guardadas.")
        return

    # Matriz onde cada linha é [título, conteúdo] já decifrados
    tabela = []
    ilegiveis = 0
    for registoNota in notasCifradas:
        try:
            nota = Nota.from_dict(registoNota)
            titulo = decifrar_para_utilizador(nota.getTitulo(), password, registo)
            conteudo = decifrar_para_utilizador(nota.getConteudoCifrado(), password, registo)
            tabela.append([titulo, conteudo])
        except Exception:
            ilegiveis += 1      #Nota adulterada ou corrompida no ficheiro

    tabela.sort(key=lambda linha: linha[0].lower())     #Ordenar os titulos por ordem alfabéticca

    print(f"Total de notas legíveis: {len(tabela)}\n")
    for indice in range(len(tabela)):
        print(LINHA_SIMPLES)
        print(f"[{indice + 1}] {tabela[indice][0]}")
        print(f"    {tabela[indice][1]}")
    if len(tabela) > 0:
        print(LINHA_SIMPLES)
    if ilegiveis > 0:
        print(f"[AVISO] {ilegiveis} nota(s) não puderam ser decifradas (dados corrompidos).")


#Menus

def menuCofre(dados: dict, username: str, password: str):
    while True:
        mostrarCabecalho()
        print(f"Sessão: {username}\n")
        print("--- MENU DO COFRE (Área Autenticada) ---")
        print("1. Criar Nova Nota Secreta")
        print("2. Listar e Decifrar Notas")
        print("3. Terminar Sessão (Logout)")
        print(LINHA_DUPLA)

        opcao = lerTexto("Escolha uma opção: ", 10)
        if opcao is None or opcao == "3":
            print("[INFO] Sessão terminada.")
            pausa()
            return
        elif opcao == "1":
            adicionarNota(dados, username, password)
        elif opcao == "2":
            listarNotas(dados, username, password)
        else:
            print("[ERRO] Opção inválida. Escolha 1, 2 ou 3.")
        pausa()


def main():
    dados = carregarDados()
    bloqueio = TemporizadorBloqueio()

    try:
        while True:
            mostrarCabecalho()
            print("--- MENU PRINCIPAL ---")
            print("1. Registo de Utilizador")
            print("2. Iniciar Sessão (Login)")
            print("0. Sair do Programa")
            print(LINHA_SIMPLES)

            opcao = lerTexto("Escolha uma opção: ", 10)
            if opcao is None or opcao == "0":
                break
            elif opcao == "1":
                registarUtilizador(dados)
                pausa()
            elif opcao == "2":
                username, password = autenticarUtilizador(dados, bloqueio)
                pausa()
                if username is not None:
                    menuCofre(dados, username, password)
                username, password = None, None     #Limpa as credenciais da memória
            else:
                print("[ERRO] Opção inválida. Escolha 1, 2 ou 0.")
                pausa()
    except KeyboardInterrupt:
        print("\n[INFO] Programa interrompido pelo utilizador.")
    except Exception as erro:
        #Resolver erros inesperados e evitar mostrar o traceback ao utilizador
        print(f"\n[ERRO] Ocorreu um erro inesperado: {erro}")
    finally:
        #Encerrar o programa e limpar as threads em segundo plano.
        try:
            bloqueio.parar_forcado()
        except Exception:
            pass
        print("\nCofre fechado. Até à próxima!")


if __name__ == "__main__":
    main()
