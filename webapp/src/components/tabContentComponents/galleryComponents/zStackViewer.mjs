// Keep the current view visible while loading the requested plane at the same zoom.
export function createZStackViewer(viewer, sources) {
  const planes = new Map();
  let requested = null;
  let displayed = null;
  let disposed = false;
  let moving = false;
  let settleTimer;

  function deferStackLoading() {
    if (!moving) {
      moving = true;
      viewer.imageLoader.clear();
      for (const [index, plane] of planes) {
        if (index !== displayed && plane.item) {
          plane.item.setPreload(false);
          plane.stale = true;
        }
      }
    }
    clearTimeout(settleTimer);
    settleTimer = setTimeout(() => {
      planes.get(displayed)?.item?.update(true);
      moving = false;
      update();
    }, 150);
  }

  viewer.addHandler("viewport-change", deferStackLoading);
  viewer.addHandler("pan", deferStackLoading);
  viewer.addHandler("zoom", deferStackLoading);

  function preload(plane) {
    if (!plane?.item) return;
    if (!plane.item.getPreload()) plane.item.setPreload(true);
    if (plane.stale) {
      plane.stale = false;
      // Hidden planes retain their previous readiness while preload is off.
      plane.item.update(true);
    }
  }

  function update() {
    if (disposed || moving || requested === null) return;

    const target = planes.get(requested)?.item;
    // OpenSeadragon updates world items in index order. Give the requested
    // plane first access to the shared image loader during a scrub.
    if (target && viewer.world.getItemAt(0) !== target) {
      viewer.world.setItemIndex(target, 0);
    }
    if (requested !== displayed) preload(planes.get(requested));
    if (target?.getFullyLoaded() && requested !== displayed) {
      const previous = planes.get(displayed)?.item;
      target.setOpacity(1);
      target.setPreload(false);
      previous?.setOpacity(0);
      if (previous && !previous.getPreload()) previous.setPreload(true);
      displayed = requested;
    }

    const wanted = new Set([requested]);
    if (planes.get(displayed)?.item?.getFullyLoaded()) {
      // Warm every depth at the current viewport, starting closest to the selection.
      for (let distance = 1; distance < sources.length; distance++) {
        if (requested - distance >= 0) wanted.add(requested - distance);
        if (requested + distance < sources.length) wanted.add(requested + distance);
      }
    }

    let pending = [...planes.values()].filter((plane) => plane.pending).length;
    for (const index of wanted) {
      const plane = planes.get(index);
      if (index !== displayed) preload(plane);
      if (!plane && pending < 3) {
        pending += 1;
        load(index);
      }
    }
  }

  function load(index) {
    const plane = { pending: true };
    planes.set(index, plane);
    viewer.addTiledImage({
      tileSource: sources[index],
      opacity: 0,
      preload: !moving,
      success: ({ item }) => {
        if (disposed) return;
        plane.pending = false;
        plane.item = item;
        if (moving) {
          item.setPreload(false);
          plane.stale = true;
        }
        if (viewer.world.getItemCount() === 1 && displayed === null) {
          viewer.viewport.goHome(true);
        }
        item.addHandler("fully-loaded-change", ({ fullyLoaded }) => {
          if (fullyLoaded && (index === requested || index === displayed)) update();
        });
        update();
      },
      error: (error) => {
        if (disposed) return;
        plane.pending = false;
        console.error("Failed to load Z layer.", error);
        update();
      },
    });
  }

  return {
    select(index) {
      if (index < 0 || index >= sources.length) return;
      const plane = planes.get(index);
      if (plane && !plane.pending && !plane.item) planes.delete(index);
      requested = index;
      update();
    },
    dispose() {
      disposed = true;
      clearTimeout(settleTimer);
      viewer.removeHandler("viewport-change", deferStackLoading);
      viewer.removeHandler("pan", deferStackLoading);
      viewer.removeHandler("zoom", deferStackLoading);
      planes.clear();
    },
  };
}
