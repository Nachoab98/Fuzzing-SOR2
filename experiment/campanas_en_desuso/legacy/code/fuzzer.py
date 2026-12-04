import subprocess
import os
import random
import string

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET_PATH = os.path.join(PROJECT_DIR, "target", "insert")
PAYLOAD_DIR = os.path.join(PROJECT_DIR, "experiment", "balanced", "payloads")
TARGET_TIMEOUT_SECONDS = 2

def generate_heavy_mutation(seed_text):
    # Radamsa: mutaciones agresivas.
    try:
        result = subprocess.run(
            ['radamsa'],
            input=seed_text.encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        raise RuntimeError(
            "No se pudo ejecutar Radamsa. Ejecuta el fuzzer dentro del Dockerfile "
            "o instala Radamsa."
        ) from error
    return result.stdout

def generate_light_mutation(seed_text):
    # Mutación ligera de Python: añade algunas letras al azar sin superar los 18 bytes
    # Esto asegura que el programa se ejecute con éxito (Clase 0)
    extra = ''.join(random.choices(string.ascii_letters, k=random.randint(1, 5)))
    return (seed_text + extra).encode()

def run_target(mutated_payload):
    try:
        result = subprocess.run(
            [TARGET_PATH, mutated_payload],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=TARGET_TIMEOUT_SECONDS,
        )
        return result.returncode, result.stderr
    except subprocess.TimeoutExpired:
        return None, b"El objetivo supero el tiempo limite"
    except (OSError, ValueError) as error:
        return None, str(error).encode()

if __name__ == "__main__":
    semillas = ["user", "test", "data", "admin"]
    os.makedirs(PAYLOAD_DIR, exist_ok=True)
    
    crashes_encontrados = 0
    exitos_encontrados = 0
    objetivo = 100 # Queremos exactamente 100 de cada uno
    max_iteraciones = objetivo * 20

    print(f"Iniciando recolección balanceada: {objetivo} éxitos y {objetivo} crashes...")
    iteracion = 0

    # El bucle corre hasta llenar la cuota de ambas clases
    while (crashes_encontrados < objetivo or exitos_encontrados < objetivo) and iteracion < max_iteraciones:
        iteracion += 1
        seed_actual = random.choice(semillas)
        
        # Lógica para balancear: elegimos qué mutación usar según lo que nos falte
        if exitos_encontrados < objetivo and (crashes_encontrados >= objetivo or random.choice([True, False])):
            payload = generate_light_mutation(seed_actual)
        else:
            try:
                payload = generate_heavy_mutation(seed_actual)
            except RuntimeError as error:
                print(f"[!] {error}")
                break

        exit_code, stderr = run_target(payload)

        if exit_code is None:
            print(f"[{iteracion}] [!] No se pudo clasificar el caso: {stderr.decode(errors='replace')}")
            continue
        
        if exit_code != 0:
            if crashes_encontrados < objetivo:
                crashes_encontrados += 1
                with open(os.path.join(PAYLOAD_DIR, f"crash_payload_{crashes_encontrados}.bin"), "wb") as f:
                    f.write(payload)
                print(f"[{iteracion}] [!] CRASH guardado ({crashes_encontrados}/{objetivo})")
        else:
            if exitos_encontrados < objetivo:
                exitos_encontrados += 1
                with open(os.path.join(PAYLOAD_DIR, f"success_payload_{exitos_encontrados}.bin"), "wb") as f:
                    f.write(payload)
                print(f"[{iteracion}] [✓] ÉXITO guardado ({exitos_encontrados}/{objetivo})")
                
    print("\n--- Recolección Finalizada ---")
    if crashes_encontrados < objetivo or exitos_encontrados < objetivo:
        print(f"Se alcanzo el limite de {max_iteraciones} iteraciones o hubo un error de entorno.")
    print(f"Total crashes (Clase 1): {crashes_encontrados}")
    print(f"Total éxitos (Clase 0): {exitos_encontrados}")