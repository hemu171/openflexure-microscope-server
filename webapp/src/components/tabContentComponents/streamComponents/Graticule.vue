<template>
  <div
    v-if="imageRect"
    class="graticule"
    :style="{
      left: `${imageRect.left}px`,
      top: `${imageRect.top}px`,
      width: `${imageRect.width}px`,
      height: `${imageRect.height}px`,
    }"
    aria-hidden="true"
  >
    <div
      v-for="n in verticalLines"
      :key="`vertical-${n}`"
      class="graticule-line vertical"
      :style="{ left: `${(n / (verticalLines + 1)) * 100}%` }"
    ></div>

    <div
      v-for="n in horizontalLines"
      :key="`horizontal-${n}`"
      class="graticule-line horizontal"
      :style="{ top: `${(n / (horizontalLines + 1)) * 100}%` }"
    ></div>
  </div>
</template>

<script>
export default {
  name: "GraticuleOverlay",

  props: {
    imageRect: {
      type: Object,
      default: null,
    },
    verticalLines: {
      type: Number,
      default: 3,
    },
    horizontalLines: {
      type: Number,
      default: 3,
    },
  },
};
</script>

<style scoped lang="less">
.graticule {
  position: absolute;
  pointer-events: none;
}

.graticule-line {
  position: absolute;
  background: rgba(255, 255, 255, 0.65);
  pointer-events: none;
}

.graticule-line.vertical {
  top: 0;
  bottom: 0;
  width: 1px;
  transform: translateX(-50%);
}

.graticule-line.horizontal {
  left: 0;
  right: 0;
  height: 1px;
  transform: translateY(-50%);
}
</style>
