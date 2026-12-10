package vrrz.pacdam.engine.controllers

import vrrz.pacdam.engine.RzEngine
import vrrz.pacdam.engine.utils.variables.RzDireccion
import kotlin.test.BeforeTest
import kotlin.test.Test
import kotlin.test.assertEquals

/**
 * Comprueba cómo se traduce un deslizamiento en una dirección. No necesita contexto
 * gráfico: el controlador solo usa la cola de direcciones y el estado de RzEngine.
 */
class RzTactilControllerTest {
    private val engine = RzEngine.INSTANCE
    private lateinit var controller: RzTactilController

    @BeforeTest
    fun preparar() {
        controller = RzTactilController()
        controller.init(engine)
        engine.direccion = RzDireccion.DERECHA
    }

    /** Toca en (x0, y0) y arrastra [pasos] eventos de (dx, dy) píxeles cada uno. */
    private fun deslizar(x0: Int, y0: Int, dx: Int, dy: Int, pasos: Int) {
        controller.touchDown(x0, y0, 0, 0)
        var x = x0
        var y = y0
        repeat(pasos) {
            x += dx
            y += dy
            controller.touchDragged(x, y, 0)
        }
        controller.touchUp(x, y, 0, 0)
    }

    @Test
    fun `deslizar hacia la izquierda cambia la direccion`() {
        deslizar(500, 500, -20, 0, RzTactilController.maxDirecciones)
        assertEquals(RzDireccion.IZQUIERDA, engine.direccion)
    }

    @Test
    fun `en pantalla la y crece hacia abajo, asi que restar y es ir hacia arriba`() {
        deslizar(500, 500, 0, -20, RzTactilController.maxDirecciones + 3)
        assertEquals(RzDireccion.ARRIBA, engine.direccion)
    }

    @Test
    fun `deslizar hacia abajo cambia la direccion`() {
        deslizar(500, 500, 0, 20, RzTactilController.maxDirecciones)
        assertEquals(RzDireccion.ABAJO, engine.direccion)
    }

    @Test
    fun `manda el eje con mas desplazamiento`() {
        deslizar(500, 500, -5, 30, RzTactilController.maxDirecciones)
        assertEquals(RzDireccion.ABAJO, engine.direccion)
    }

    @Test
    fun `un deslizamiento demasiado corto no cambia la direccion`() {
        engine.direccion = RzDireccion.ARRIBA
        deslizar(500, 500, 20, 0, RzTactilController.maxDirecciones - 1)
        assertEquals(RzDireccion.ARRIBA, engine.direccion)
    }

    @Test
    fun `un toque sin arrastre no cambia la direccion`() {
        engine.direccion = RzDireccion.IZQUIERDA
        deslizar(500, 500, 0, 0, 0)
        assertEquals(RzDireccion.IZQUIERDA, engine.direccion)
    }
}
