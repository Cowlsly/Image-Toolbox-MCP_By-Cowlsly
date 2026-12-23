"""AssetProof measurements on decoded display frames. No paths, metadata or uploads."""

from PIL import ImageChops


def frame_metrics(im):
    rgba = im.convert("RGBA")
    alpha = rgba.getchannel("A")
    histogram = alpha.histogram()
    partial = alpha.point([0] + [255] * 254 + [0])
    # A light matte on a soft edge is a review cue. White artwork can also trigger it.
    light = rgba.convert("L").point([0] * 240 + [255] * 16)
    candidates = ImageChops.multiply(partial, light).histogram()[255]
    width, height = im.size
    perimeter = 0
    for box in [(0, 0, width, 1)] + ([(0, height - 1, width, height)] if height > 1 else []):
        perimeter += alpha.crop(box).histogram()[255]
    if height > 2:
        for x in {0, width - 1}:
            perimeter += alpha.crop((x, 1, x + 1, height - 1)).histogram()[255]
    return {
        "size": [width, height],
        "transparent_pixels": histogram[0],
        "partial_alpha_pixels": sum(histogram[1:255]),
        "opaque_pixels": histogram[255],
        "opaque_perimeter_pixels": perimeter,
        "light_matte_candidates": candidates,
        "visible_bounds": alpha.getbbox(),
        "duration_ms": im.info.get("duration"),
        "disposal": getattr(im, "disposal_method", None),
    }
