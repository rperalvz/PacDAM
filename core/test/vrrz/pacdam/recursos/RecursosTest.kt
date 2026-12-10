package vrrz.pacdam.recursos

import com.badlogic.gdx.files.FileHandle
import com.badlogic.gdx.graphics.g2d.BitmapFont
import com.badlogic.gdx.graphics.g2d.TextureAtlas
import java.io.File
import javax.imageio.ImageIO
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertTrue

/**
 * Comprueba que los recursos de assets/skins encajan con lo que pide el código.
 * Usa los parsers de libGDX, que no necesitan contexto gráfico.
 */
class RecursosTest {
    private val skins = File(System.getProperty("assets.dir") ?: "../assets", "skins")

    private fun atlas() = TextureAtlas.TextureAtlasData(
        FileHandle(File(skins, "uiskin.atlas")), FileHandle(skins), false
    )

    /** Regiones que leen PacMan.kt, Ghost.kt (BLINKY), PacDot.kt y el TextField de uiskin.json. */
    private val regionesUsadas: List<String> =
        listOf("pac_o", "pacdot", "cursor") +
            "rldu".flatMap { d -> listOf("pac_${d}0", "pac_${d}1", "bly_${d}0", "bly_${d}1") }

    @Test
    fun `el atlas contiene todas las regiones que usa el codigo`() {
        val nombres = atlas().regions.map { it.name }.toSet()
        val faltan = regionesUsadas.filterNot { it in nombres }
        assertTrue(faltan.isEmpty(), "Faltan regiones en uiskin.atlas: $faltan")
    }

    @Test
    fun `todas las regiones del atlas caben en la hoja y no estan vacias`() {
        val datos = atlas()
        val pagina = datos.pages.single()
        val imagen = ImageIO.read(pagina.textureFile.file())
        for (r in datos.regions) {
            assertTrue(
                r.left >= 0 && r.top >= 0 && r.left + r.width <= imagen.width && r.top + r.height <= imagen.height,
                "La región ${r.name} se sale de ${pagina.textureFile.name()} (${imagen.width}x${imagen.height})"
            )
            val opaca = (r.left until r.left + r.width).any { x ->
                (r.top until r.top + r.height).any { y -> (imagen.getRGB(x, y) ushr 24) != 0 }
            }
            assertTrue(opaca, "La región ${r.name} está vacía")
        }
    }

    @Test
    fun `el fondo del laberinto mide 28x31 casillas de 20 px`() {
        val imagen = ImageIO.read(File(skins, "laberinto.png"))
        assertEquals(28 * 20, imagen.width)
        assertEquals(31 * 20, imagen.height)
    }

    @Test
    fun `la fuente tiene los caracteres de la interfaz y de un email`() {
        val fuente = BitmapFont.BitmapFontData(FileHandle(File(skins, "pacfont.fnt")), false)
        assertTrue(File(skins, File(fuente.imagePaths.single()).name).exists(), "No existe la página de la fuente")
        val textos = "INTRODUCE TU EMAIL" + "ENVIAR" + "VOLVER AL INICIO" +
            "abcdefghijklmnopqrstuvwxyz0123456789@._-+"
        for (c in textos.toSet()) {
            assertNotNull(fuente.getGlyph(c), "La fuente no tiene el carácter '$c'")
        }
    }
}
