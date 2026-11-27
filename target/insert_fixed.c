#include <stdio.h>
#include <string.h>

int insert_record(const char *data) {
    char query_buffer[50];
    const char *prefix = "INSERT INTO tabla VALUES ('";
    const char *suffix = "');";

    size_t required = strlen(prefix) + strlen(data) + strlen(suffix) + 1;
    if (required > sizeof(query_buffer)) {
        fprintf(stderr, "Entrada demasiado larga: se requieren %zu bytes, disponibles %zu\n",
                required, sizeof(query_buffer));
        return 1;
    }

    int written = snprintf(query_buffer, sizeof(query_buffer), "%s%s%s", prefix, data, suffix);
    if (written < 0 || (size_t)written >= sizeof(query_buffer)) {
        fprintf(stderr, "No fue posible construir la consulta\n");
        return 1;
    }

    printf("Ejecutando: %s\n", query_buffer);
    return 0;
}

int main(int argc, char *argv[]) {
    if (argc != 2) {
        printf("Uso: %s <datos>\n", argv[0]);
        return 1;
    }

    return insert_record(argv[1]);
}
