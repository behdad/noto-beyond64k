// Time one outline per Unicode code point in the font's nominal cmap.
#include <hb.h>

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <iterator>
#include <vector>

static void require(bool ok, const char *message) {
    if (!ok) {
        std::fprintf(stderr, "%s\n", message);
        std::exit(1);
    }
}

int main(int argc, char **argv) {
    require(argc == 2, "Usage: bench-draw FONT.ttf");
    hb_face_t *face = hb_face_create_from_file_or_fail(argv[1], 0);
    require(face, argv[1]);
    const char *backends[] = {"ot", "fontations", "ft"};
    constexpr unsigned count = std::size(backends);
    hb_font_t *fonts[count];
    hb_variation_t weight{HB_TAG('w', 'g', 'h', 't'), 400};
    for (unsigned k = 0; k < count; ++k) {
        fonts[k] = hb_font_create(face);
        require(hb_font_set_funcs_using(fonts[k], backends[k]), backends[k]);
        hb_font_set_variations(fonts[k], &weight, 1);
    }

    // Resolve each mapping once. Aliases count once per code point.
    hb_set_t *unicodes = hb_set_create();
    hb_face_collect_unicodes(face, unicodes);
    std::vector<hb_codepoint_t> glyphs;
    hb_codepoint_t cp = HB_SET_VALUE_INVALID;
    while (hb_set_next(unicodes, &cp)) {
        hb_codepoint_t glyph;
        require(hb_font_get_nominal_glyph(fonts[0], cp, &glyph), "Missing mapping");
        glyphs.push_back(glyph);
    }
    hb_set_destroy(unicodes);
    require(!glyphs.empty(), "No Unicode mappings");
    std::printf("%s %zu code points\n", argv[1], glyphs.size());

    hb_draw_funcs_t *draw = hb_draw_funcs_create();
    constexpr unsigned runs = 9;
    std::array<double, runs> times[count];
    // Warm each backend once, then rotate which one runs first.
    for (unsigned pass = 0; pass <= runs; ++pass) {
        for (unsigned j = 0; j < count; ++j) {
            unsigned k = (j + pass) % count;
            auto start = std::clock();
            for (auto gid : glyphs)
                require(hb_font_draw_glyph_or_fail(fonts[k], gid, draw, nullptr),
                        "Could not draw glyph");
            double ms = 1000.0 * (std::clock() - start) / CLOCKS_PER_SEC;
            if (pass)
                times[k][pass - 1] = ms;
        }
    }
    for (unsigned k = 0; k < count; ++k) {
        auto &samples = times[k];
        std::sort(samples.begin(), samples.end());
        double ms = samples[runs / 2];
        std::printf("%s %.3f ms total, %.3f ms per 1,000 code points\n",
                    backends[k], ms, ms * 1000 / glyphs.size());
        hb_font_destroy(fonts[k]);
    }
    hb_draw_funcs_destroy(draw);
    hb_face_destroy(face);
}
