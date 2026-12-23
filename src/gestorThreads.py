import time
import threading
import os
import subprocess


#Função simples para limpar a consola dependendo do sistema operativo
def limpar_ecra():
    comando = "cls" if os.name == "nt" else "clear"
    subprocess.run(comando, shell=True)


#Gere o bloqueio temporizado por threads contra ataques de força bruta.
class TemporizadorBloqueio:
    def __init__(self):
        self.bloqueado = False
        self.thread_ativa = None
        self._lock = threading.Lock()

    def _contador_regressivo(self, segundos: int):
        time.sleep(segundos)
        with self._lock:
            self.bloqueado = False
        print("\n[INFO] O bloqueio terminou. Já pode tentar iniciar sessão novamente.")

    def iniciar_bloqueio(self, segundos: int = 30):
        with self._lock:
            self.bloqueado = True
        print(f"\n[AVISO] Demasiadas tentativas falhadas! Sistema bloqueado por {segundos} segundos.")
        self.thread_ativa = threading.Thread(target=self._contador_regressivo, args=(segundos,))
        self.thread_ativa.daemon = True
        self.thread_ativa.start()

    def esta_bloqueado(self) -> bool:
        with self._lock:
            return self.bloqueado

    #"Encerramento" limpo (graceful shutdown).
    def parar_forcado(self):
        pass
