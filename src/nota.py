class Nota:
    def __init__(self, titulo: str, conteudoCifrado: str):
        #O titulo e o conteúdo já chegam cifrados
        self._titulo = ""
        self._conteudoCifrado = ""
        self.setTitulo(titulo)
        self.setConteudoCifrado(conteudoCifrado)

    #Getters
    def getTitulo(self) -> str:
        return self._titulo

    def getConteudoCifrado(self) -> str:
        return self._conteudoCifrado

    # Setters
    def setTitulo(self, titulo: str):
        if not isinstance(titulo, str) or titulo == "":
            raise ValueError("O título da nota tem de ser um texto não vazio.")
        self._titulo = titulo

    def setConteudoCifrado(self, conteudoCifrado: str):
        if not isinstance(conteudoCifrado, str) or conteudoCifrado == "":
            raise ValueError("O conteúdo cifrado tem de ser um texto não vazio.")
        self._conteudoCifrado = conteudoCifrado

    #Formatação para o JSON
    def to_dict(self) -> dict:
        return {
            "titulo": self._titulo,
            "conteudo_cifrado": self._conteudoCifrado
        }

    @staticmethod
    def from_dict(dicionario: dict):
        if not isinstance(dicionario, dict):
            raise ValueError("Registo de nota inválido.")
        return Nota(dicionario.get("titulo"), dicionario.get("conteudo_cifrado"))

    def __str__(self) -> str:
        #Mostra só parte do titulo cifrado. Os textos cifrados são longos, é desnecessário estar a mostrar texto ilegivel
        return f"Nota cifrada (título: {self._titulo[:12]}... | {len(self._conteudoCifrado)} caracteres cifrados)"
