// Time the outlines for the same 1,000 Han characters as bench.cjs.
#include <hb.h>

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstdlib>
#include <ctime>

static void require(bool ok, const char *message) {
    if (!ok) {
        std::fprintf(stderr, "%s\n", message);
        std::exit(1);
    }
}

static double measure(const char *path, const char *backend) {
    hb_face_t *face = hb_face_create_from_file_or_fail(path, 0);
    require(face, path);
    hb_font_t *font = hb_font_create(face);
    require(hb_font_set_funcs_using(font, backend), backend);
    hb_variation_t weight{HB_TAG('w', 'g', 'h', 't'), 400};
    hb_font_set_variations(font, &weight, 1);
    hb_draw_funcs_t *draw = hb_draw_funcs_create();
    std::array<hb_codepoint_t, 1000> glyphs;
    for (unsigned i = 0; i < glyphs.size(); ++i)
        require(hb_font_get_nominal_glyph(font, 0x4E00 + i, &glyphs[i]),
                "Missing Han character");

    auto start = std::clock();
    for (auto gid : glyphs)
        require(hb_font_draw_glyph_or_fail(font, gid, draw, nullptr),
                "Could not draw glyph");
    double ms = 1000.0 * (std::clock() - start) / CLOCKS_PER_SEC;
    hb_draw_funcs_destroy(draw);
    hb_font_destroy(font);
    hb_face_destroy(face);
    return ms;
}

int main(int argc, char **argv) {
    require(argc == 3, "Usage: bench-draw FLAT.ttf VARC.ttf");
    const char *backends[] = {"ot", "ft", "fontations"};
    constexpr unsigned runs = 101;
    std::array<double, runs> times[3][2];
    // Rotate the backend order and alternate which font runs first.
    for (unsigned pass = 0; pass <= runs; ++pass) {
        for (unsigned j = 0; j < 3; ++j) {
            unsigned k = (j + pass) % 3;
            for (unsigned i = 0; i < 2; ++i) {
                unsigned f = (i + pass) % 2;
                double ms = measure(argv[1 + f], backends[k]);
                if (pass)
                    times[k][f][pass - 1] = ms;
            }
        }
    }
    for (unsigned k = 0; k < 3; ++k) {
        for (auto &samples : times[k])
            std::sort(samples.begin(), samples.end());
        double flat = times[k][0][runs / 2], varc = times[k][1][runs / 2];
        std::printf("%s flat %.3f ms VARC %.3f ms | %.2fx flat | %.2fx HarfBuzz VARC\n",
                    backends[k], flat, varc, varc / flat, varc / times[0][1][runs / 2]);
    }
}
