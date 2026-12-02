"""Planificadores de la accion de remediacion.

- PlanificadorFijo: correspondencia fija entre el control del hallazgo y su accion. Es la
  contingencia prevista que se uso en el piloto.
- ConectorModeloLenguaje: conector para un modelo de lenguaje local servido con Ollama.
  Se incluye para el trabajo futuro y NO se ha evaluado en este trabajo. Si el modelo no
  responde o su propuesta no es valida, vuelve a la correspondencia fija.
"""
import json
from remediacion.politica import ACCIONES

class PlanificadorFijo:
    def proponer(self, hallazgo):
        c = hallazgo['control']
        return dict(accion=ACCIONES.get(c), control=c, servidor=hallazgo['servidor'], valor=hallazgo['valor_catalogo'],
                    entorno='replicas', procedencia=hallazgo['procedencia'], justificacion='correspondencia fija del catalogo')

class ConectorModeloLenguaje:          # no evaluado
    def __init__(self, url='http://localhost:11434/api/generate', modelo='llama3.1:8b', reserva=None):
        self.url, self.modelo, self.reserva = url, modelo, reserva or PlanificadorFijo()

    def proponer(self, hallazgo):
        try:
            import urllib.request
            consulta = ('Devuelve solo JSON con los campos accion, control, servidor, valor. Acciones permitidas: '
                        + json.dumps(ACCIONES) + '. Hallazgo: ' + json.dumps(hallazgo))
            req = urllib.request.Request(self.url, data=json.dumps(dict(model=self.modelo, prompt=consulta, stream=False)).encode(),
                                         headers={'Content-Type': 'application/json'})
            prop = json.loads(json.loads(urllib.request.urlopen(req, timeout=20).read())['response'])
            prop.update(entorno='replicas', procedencia=hallazgo['procedencia'])
            return prop
        except Exception:
            return self.reserva.proponer(hallazgo)
