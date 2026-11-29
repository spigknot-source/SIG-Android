package br.gov.sp.pcsp.launcher

import java.io.File
import javax.xml.parsers.DocumentBuilderFactory
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.w3c.dom.Element

/** Contratos de layout e manifesto da ferramenta Converter vídeo e do seu botão no menu FFmpeg. */
class VideoConversionLayoutTest {
    private val ns = "http://schemas.android.com/apk/res/android"

    private fun layoutDir(): File =
        listOf(File("src/main/res/layout"), File("app/src/main/res/layout")).first { it.isDirectory }

    private fun parseXml(file: File): Element =
        DocumentBuilderFactory.newInstance().apply { isNamespaceAware = true }
            .newDocumentBuilder().parse(file).documentElement

    private fun findById(root: Element, id: String): Element? {
        val nodes = root.getElementsByTagName("*")
        for (i in 0 until nodes.length) {
            val el = nodes.item(i) as? Element ?: continue
            val attr = el.getAttributeNS(ns, "id")
            if (attr == "@+id/$id" || attr == "@id/$id") return el
        }
        return null
    }

    @Test fun ffmpegMenuConvertCardMatchesStandardToolCardPattern() {
        val root = parseXml(File(layoutDir(), "activity_ffmpeg.xml"))
        val convertCard = findById(root, "button_convert_video")
        val rotateCard = findById(root, "button_rotate_video")
        assertNotNull("Botão button_convert_video ausente em activity_ffmpeg.xml", convertCard)
        assertNotNull("Botão de referência button_rotate_video ausente", rotateCard)

        assertEquals(rotateCard!!.tagName, convertCard!!.tagName)
        assertEquals(rotateCard.getAttributeNS(ns, "layout_width"), convertCard.getAttributeNS(ns, "layout_width"))
        assertEquals(rotateCard.getAttributeNS(ns, "layout_height"), convertCard.getAttributeNS(ns, "layout_height"))
        assertEquals(rotateCard.getAttributeNS(ns, "layout_weight"), convertCard.getAttributeNS(ns, "layout_weight"))
        assertEquals(rotateCard.getAttributeNS(ns, "background"), convertCard.getAttributeNS(ns, "background"))
        assertEquals(rotateCard.getAttributeNS(ns, "padding"), convertCard.getAttributeNS(ns, "padding"))
        assertEquals(rotateCard.getAttributeNS(ns, "gravity"), convertCard.getAttributeNS(ns, "gravity"))
        assertEquals(rotateCard.getAttributeNS(ns, "orientation"), convertCard.getAttributeNS(ns, "orientation"))
        assertEquals(rotateCard.getAttributeNS(ns, "foreground"), convertCard.getAttributeNS(ns, "foreground"))

        val icon = convertCard.getElementsByTagName("ImageView").item(0) as? Element
        val label = convertCard.getElementsByTagName("TextView").item(0) as? Element
        assertNotNull("Ícone ausente no card Converter vídeo", icon)
        assertNotNull("Texto ausente no card Converter vídeo", label)
        assertEquals("@drawable/ic_ffmpeg_convert_video", icon!!.getAttributeNS(ns, "src"))
        assertEquals("34dp", icon.getAttributeNS(ns, "layout_width"))
        assertEquals("34dp", icon.getAttributeNS(ns, "layout_height"))
        assertEquals("Converter vídeo", label!!.getAttributeNS(ns, "text"))
        assertEquals("16sp", label.getAttributeNS(ns, "textSize"))
        assertEquals("bold", label.getAttributeNS(ns, "textStyle"))
    }

    @Test fun converterLayoutUsesStandardFfmpegFrameScrollFooterAndOutputBlocks() {
        val root = parseXml(File(layoutDir(), "activity_ffmpeg_convert_video.xml"))
        assertEquals("FrameLayout", root.tagName)
        val scroll = root.getElementsByTagName("ScrollView").item(0) as Element
        assertEquals("76dp", scroll.getAttributeNS(ns, "paddingBottom"))
        assertEquals("false", scroll.getAttributeNS(ns, "clipToPadding"))
        val include = root.getElementsByTagName("include").item(0) as Element
        assertEquals("@layout/view_sig_echo_footer", include.getAttribute("layout"))

        // Botões padrão de entrada (+), seta, pasta de saída e execução
        val selectBtn = findById(root, "button_select_video")
        val folderBtn = findById(root, "button_select_output_folder")
        val convertBtn = findById(root, "button_convert")
        assertNotNull(selectBtn)
        assertNotNull(folderBtn)
        assertNotNull(convertBtn)
        assertEquals("@drawable/ic_ffmpeg_select_file", selectBtn!!.getAttributeNS(ns, "src"))
        assertEquals("@drawable/ffmpeg_outline_button_bg", selectBtn.getAttributeNS(ns, "background"))
        assertEquals("@drawable/ic_ffmpeg_folder", folderBtn!!.getAttributeNS(ns, "src"))
        assertEquals("@drawable/ffmpeg_outline_green_button_bg", convertBtn!!.getAttributeNS(ns, "background"))
        assertEquals("@drawable/ic_ffmpeg_convert_video", convertBtn.getAttributeNS(ns, "src"))

        // Blocos diretos de convert_body exigidos pelo FfmpegCommandPresenter e FfmpegTaskTracker
        val body = findById(root, "convert_body")!!
        val directChildIds = (0 until body.childNodes.length)
            .mapNotNull { body.childNodes.item(it) as? Element }
            .map { it.getAttributeNS(ns, "id").substringAfter('/') }
            .filter { it.isNotBlank() }
        val expectedOrder = listOf("progress", "output_file_name", "output_actions", "output_stats", "status")
        val positions = expectedOrder.map { id ->
            val idx = directChildIds.indexOf(id)
            assertTrue("Filho direto '$id' ausente em convert_body", idx >= 0)
            idx
        }
        assertEquals("Ordem dos blocos de saída/status fora do padrão FFmpeg", positions.sorted(), positions)

        assertNotNull(findById(root, "button_save_to_folder"))
        assertNotNull(findById(root, "button_output_folder"))
        assertNotNull(findById(root, "button_output_share"))
        assertNotNull(findById(root, "advanced_section"))
        assertNotNull(findById(root, "estimate_text"))
        assertEquals(null, findById(root, "help_presets"))
        val customBtn = findById(root, "preset_custom")
        val customLabel = findById(root, "preset_custom_label")
        assertNotNull(customBtn)
        assertNotNull(customLabel)
        assertEquals("Custom", customLabel!!.getAttributeNS(ns, "text"))
        assertEquals("-90", customLabel.getAttributeNS(ns, "rotation"))

        val parallelCheck = findById(root, "check_parallel_keyframes")
        val parallelHelp = findById(root, "help_parallel_keyframes")
        val parallelContainer = findById(root, "parallel_segments_container")
        val parallelInput = findById(root, "input_parallel_segments")
        val parallelSegmentsHelp = findById(root, "help_parallel_segments")
        assertNotNull(parallelCheck)
        assertNotNull(parallelHelp)
        assertNotNull(parallelContainer)
        assertNotNull(parallelInput)
        assertNotNull(parallelSegmentsHelp)
        assertEquals("true", parallelCheck!!.getAttributeNS(ns, "checked"))
        assertEquals("gone", parallelContainer!!.getAttributeNS(ns, "visibility"))
        assertEquals("number", parallelInput!!.getAttributeNS(ns, "inputType"))
    }

    @Test fun converterActivityUsesSingleTopForShareReplacement() {
        val manifestFile = listOf(File("src/main/AndroidManifest.xml"), File("app/src/main/AndroidManifest.xml")).first { it.isFile }
        val root = parseXml(manifestFile)
        val activities = root.getElementsByTagName("activity")
        val converter = (0 until activities.length)
            .map { activities.item(it) as Element }
            .firstOrNull { it.getAttributeNS(ns, "name") == ".FfmpegConvertVideoActivity" }
        assertTrue("FfmpegConvertVideoActivity ausente no AndroidManifest.xml", converter != null)
        assertEquals("singleTop", converter!!.getAttributeNS(ns, "launchMode"))
        assertEquals("true", converter.getAttributeNS(ns, "exported"))
    }
}
