import os
import math
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, precision_score, recall_score

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAYLOAD_DIR = os.path.join(PROJECT_DIR, "experiment", "balanced", "payloads")

def calculate_entropy(payload_bytes):
    """
    Calcula la entropía de Shannon. Alta entropía = mayor aleatoriedad/caos en los bytes.
    """
    if not payload_bytes:
        return 0
    entropy = 0
    for x in range(256):
        # Cuenta la probabilidad de aparición de cada byte posible (0 a 255)
        p_x = payload_bytes.count(x) / len(payload_bytes)
        if p_x > 0:
            entropy += - p_x * math.log2(p_x)
    return entropy

def extract_features(payload_bytes):
    """
    Extrae las 4 métricas clave (features) de cada binario.
    """
    length = len(payload_bytes)
    non_printable = sum(1 for b in payload_bytes if b < 32 or b > 126)
    format_chars = payload_bytes.count(b'%')
    entropy = calculate_entropy(payload_bytes)
    
    return [length, non_printable, format_chars, entropy]

def build_dataset():
    """
    Lee la carpeta payloads y etiqueta: 1 para crash, 0 para ejecución normal.
    """
    X = []
    y = []
    folder = PAYLOAD_DIR
    
    for filename in os.listdir(folder):
        if filename.endswith('.bin'):
            filepath = os.path.join(folder, filename)
            with open(filepath, 'rb') as f:
                payload = f.read()
                
            features = extract_features(payload)
            X.append(features)
            
            if "crash" in filename:
                y.append(1)
            else:
                y.append(0)
                
    return np.array(X), np.array(y)

if __name__ == "__main__":
    print("Construyendo dataset desde la carpeta 'payloads'...")
    X, y = build_dataset()
    
    if len(y) < 10 or len(set(y)) < 2:
        print("Error: Dataset insuficiente o desbalanceado. Corré fuzzer.py nuevamente.")
        exit()

    print(f"Total de muestras procesadas: {len(y)} (Crashes: {sum(y)} | Exitosos: {len(y)-sum(y)})")

    # Dividimos: 80% para entrenar, 20% para que el modelo rinda examen
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    models = {
        "Regresión Logística": LogisticRegression(max_iter=1000),
        "Support Vector Machine (SVM)": SVC(),
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42)
    }

    print("\n--- Resultados Comparativos de los Modelos ML ---")
    
    for name, model in models.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        
        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        
        print(f"\n{name}:")
        print(f" - Exactitud (Accuracy) : {acc:.2f}")
        print(f" - Precisión (Precision): {prec:.2f}")
        print(f" - Recall (Sensibilidad): {rec:.2f}")