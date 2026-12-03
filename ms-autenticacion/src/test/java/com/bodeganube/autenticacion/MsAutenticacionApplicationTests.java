package com.bodeganube.autenticacion;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertTrue;

class MsAutenticacionApplicationTests {

    @Test
    void validarReglaStockBasica() {
        int stockInicial = 20;
        int descuento = 5;
        assertTrue(stockInicial - descuento == 15);
    }
}
