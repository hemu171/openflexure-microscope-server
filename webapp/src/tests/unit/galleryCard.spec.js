import { expect, it } from "vitest";
import GalleryCard from "@/components/tabContentComponents/galleryComponents/galleryCard.vue";

it.each([100, 200])("uses modification time %i as the thumbnail version", (modified) => {
  const url = GalleryCard.computed.thumbnailPath.call({
    dataUri: "/data",
    itemData: { thumbnail_source: "scan/thumbnail.jpg", created: 50, modified },
  });

  expect(url).toBe(`/data/scan/thumbnail.jpg?version=${modified}`);
});
