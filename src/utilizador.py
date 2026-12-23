from nota import Nota


class Utilizador:
    def __init__(self, username: str, hashPassword: str, salt: str):
        self._username = ""
        self._hashPassword = ""
        self._salt = ""
        self._notas = []          
        self.setUsername(username)
        self.setHashPassword(hashPassword)
        self.setSalt(salt)

    # Getters 
    def getUsername(self) -> str:
        return self._username

    def getHashPassword(self) -> str:
        return self._hashPassword

    def getSalt(self) -> str:
        return self._salt

    def getNotas(self) -> list:
        return list(self._notas)   # cópia para proteger a lista

    #Setters
    def setUsername(self, username: str):
        if not isinstance(username, str) or username == "":
            raise ValueError("Username inválido.")
        self._username = username

    def setHashPassword(self, hashPassword: str):
        if not isinstance(hashPassword, str) or hashPassword == "":
            raise ValueError("Hash da password inválida.")
        self._hashPassword = hashPassword

    def setSalt(self, salt: str):
        if not isinstance(salt, str) or salt == "":
            raise ValueError("Salt inválido.")
        self._salt = salt

    def setNotas(self, notas: list):
        if not isinstance(notas, list):
            raise ValueError("A coleção de notas tem de ser uma lista.")
        for nota in notas:
            if not isinstance(nota, Nota):
                raise ValueError("A coleção só pode conter objetos do tipo Nota.")
        self._notas = list(notas)

    
    def adicionarNota(self, nota: Nota):
        if not isinstance(nota, Nota):
            raise ValueError("Só é possível adicionar objetos do tipo Nota.")
        self._notas.append(nota)

    #Formato para o JSON
    def to_dict(self) -> dict:
        return {
            "hash_password": self._hashPassword,
            "salt": self._salt,
            "notas": [nota.to_dict() for nota in self._notas]
        }

    @staticmethod
     #Cria um Utilizador a partir do JSON. Ignora notas inválidas.
    def from_dict(username: str, dicionario: dict): 
       
        if not isinstance(dicionario, dict):
            raise ValueError("Registo de utilizador inválido.")
        utilizador = Utilizador(username, dicionario.get("hash_password"), dicionario.get("salt"))
        notas = dicionario.get("notas", [])
        if isinstance(notas, list):
            for registo in notas:
                try:
                    utilizador.adicionarNota(Nota.from_dict(registo))
                except ValueError:
                    continue
        return utilizador

    def __str__(self) -> str:
        return f"Utilizador '{self._username}' com {len(self._notas)} nota(s) no cofre"
