#include <stdio.h> 
#include <string.h>

void insert_record(char *data) {
    char query_buffer[50];
    
    // Vulnerabilidad intencional: sprintf copia los datos sin límite de tamaño
    // Esto simula la inserción de un dato en una estructura o base
    sprintf(query_buffer, "INSERT INTO tabla VALUES ('%s');", data);
    
    printf("Ejecutando: %s\n", query_buffer);
}

int main(int argc, char *argv[]) {
    if (argc != 2) {
        printf("Uso: %s <datos>\n", argv[0]);
        return 1;
    }
    
    insert_record(argv[1]);
    
    return 0;
}