// Run the real SIGFM matcher on dumped press images, like fprintd does.
// usage: sigfm_cli REF.pgm... -- PROBE.pgm...   (prints best score per probe)
// Images get the same smoothing as the elanspi driver applies before matching.
#include "sigfm.hpp"
#include <opencv2/opencv.hpp>
#include <cstdio>
#include <string>
#include <vector>
static SigfmImgInfo* load(const char* path) {
    cv::Mat im = cv::imread(path, cv::IMREAD_GRAYSCALE);
    if (im.empty()) { std::fprintf(stderr, "cannot read %s\n", path); std::exit(1); }
    cv::GaussianBlur(im, im, cv::Size(7, 7), 1.2);
    return sigfm_extract(im.data, im.cols, im.rows);
}
int main(int argc, char** argv) {
    std::vector<SigfmImgInfo*> refs; int i = 1;
    for (; i < argc && std::string(argv[i]) != "--"; i++) refs.push_back(load(argv[i]));
    for (i++; i < argc; i++) {
        SigfmImgInfo* p = load(argv[i]); int best = 0;
        for (auto* r : refs) best = std::max(best, sigfm_match_score(r, p));
        std::printf("%s %d\n", argv[i], best);
        sigfm_free_info(p);
    }
}
