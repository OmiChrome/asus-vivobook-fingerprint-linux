// Score every image against every other with the real SIGFM matcher (as the
// elanspi driver feeds it: 7x7 Gaussian smoothing first).
// usage: sigfm_matrix LIST.txt OUT.bin   (LIST: one .pgm path per line)
// OUT: int32 n, int32 keypoints[n], int32 score[n][n] (score[r][p]: ref r, probe p)
#include "sigfm.hpp"
#include <opencv2/opencv.hpp>
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
int main(int argc, char** argv) {
    if (argc != 3) { std::fprintf(stderr, "usage: %s LIST OUT\n", argv[0]); return 1; }
    std::ifstream in(argv[1]); std::string line; std::vector<SigfmImgInfo*> v; std::vector<int> kp;
    while (std::getline(in, line)) {
        if (line.empty()) continue;
        cv::Mat im = cv::imread(line, cv::IMREAD_GRAYSCALE);
        if (im.empty()) { std::fprintf(stderr, "cannot read %s\n", line.c_str()); return 1; }
        cv::GaussianBlur(im, im, cv::Size(7, 7), 1.2);
        v.push_back(sigfm_extract(im.data, im.cols, im.rows));
        kp.push_back(sigfm_keypoints_count(v.back()));
    }
    int n = v.size();
    std::vector<int> s((size_t)n * n, 0);
    #pragma omp parallel for schedule(dynamic)
    for (int r = 0; r < n; r++)
        for (int p = 0; p < n; p++)
            if (r != p) s[(size_t)r * n + p] = sigfm_match_score(v[p], v[r]);
    FILE* f = std::fopen(argv[2], "wb");
    std::fwrite(&n, 4, 1, f); std::fwrite(kp.data(), 4, n, f); std::fwrite(s.data(), 4, s.size(), f);
    std::fclose(f);
    std::printf("%d images scored\n", n);
}
