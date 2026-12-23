"""AssetProof contract checks through a real SDK client with synthetic image files."""

import hashlib

from PIL import Image

from tests.integration.test_server import _Fixtures


class AssetProofTests(_Fixtures):
    async def test_transparency_repair_and_receipts(self):
        from mcp import Client

        from imagetoolbox_mcp.sandbox import InputRoot
        from imagetoolbox_mcp.server import build_server

        path = self.root_dir / "stamp.png"
        im = Image.new("RGBA", (4, 3), (23, 14, 79, 0))
        im.putpixel((1, 1), (255, 255, 255, 128))
        im.putpixel((2, 1), (5, 5, 5, 255))
        im.save(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        async with Client(build_server(InputRoot(self.root_dir))) as c:
            args = {
                "path": path.name,
                "target": {"width": 4, "format": "PNG", "require_transparency": True},
            }
            receipt = (await c.call_tool("image_inspect", args)).structured_content["qa_receipt"]
            self.assertEqual(receipt["source_sha256"], digest)
            self.assertTrue(receipt["target_met"])
            frame = receipt["frames"][0]
            self.assertEqual(
                (
                    frame["transparent_pixels"],
                    frame["opaque_perimeter_pixels"],
                    frame["light_matte_candidates"],
                ),
                (10, 0, 1),
            )
            out = (
                await c.call_tool(
                    "image_convert", {"path": path.name, "format": "png", "clean_hidden_rgb": True}
                )
            ).structured_content["output"]
            with Image.open(self.root_dir / out) as repaired:
                self.assertEqual(repaired.getpixel((0, 0)), (0, 0, 0, 0))
                self.assertEqual(repaired.getpixel((1, 1)), im.getpixel((1, 1)))
            args["path"] = "b.jpg"
            opaque = (await c.call_tool("image_inspect", args)).structured_content["qa_receipt"]
            self.assertFalse(opaque["target_met"])
            self.assertEqual(opaque["frames"][0]["opaque_perimeter_pixels"], 28)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest)

    def test_animation_receipt(self):
        from imagetoolbox_mcp.engine import EngineError, Limits, inspect_image

        path = self.root_dir / "pulse.gif"
        frames = [Image.new("P", (8, 8), 0) for _ in range(2)]
        for i, frame in enumerate(frames):
            frame.putpalette([0, 0, 0, 255, 0, 0] + [0] * 762)
            frame.putpixel((i, i), 1)
        frames[0].save(
            path,
            save_all=True,
            append_images=frames[1:],
            transparency=0,
            disposal=2,
            loop=3,
            duration=[40, 90],
        )
        before = path.read_bytes()
        receipt = inspect_image(path, quality_check=True)["qa_receipt"]
        self.assertEqual((receipt["frame_count"], receipt["loop"]), (2, 3))
        self.assertEqual([f["duration_ms"] for f in receipt["frames"]], [40, 90])
        self.assertEqual([f["disposal"] for f in receipt["frames"]], [2, 2])
        self.assertFalse(receipt["consistent_bounds"])
        self.assertTrue(receipt["consistent_canvas"])
        with self.assertRaises(EngineError) as caught:
            inspect_image(path, Limits(max_pixels=64), quality_check=True)
        self.assertEqual(caught.exception.code, "qa_limit")
        self.assertEqual(path.read_bytes(), before)
