<template>
  <div class="image-navigation-controls">
    <button
      type="button"
      class="uk-button uk-button-default navigation-button"
      :disabled="isFirst"
      @click="$emit('previous')"
    >
      <span class="material-symbols-outlined"> chevron_left </span>
    </button>

    <div class="image-position">
      <input
        v-model.number="imageNumber"
        class="image-number-input"
        type="number"
        min="1"
        :max="imageCount"
        @change="jumpToImage"
        @keyup.enter="jumpToImage"
      />

      <span> / {{ imageCount }} images </span>
    </div>

    <button
      type="button"
      class="uk-button uk-button-default navigation-button"
      :disabled="isLast"
      @click="$emit('next')"
    >
      <span class="material-symbols-outlined"> chevron_right </span>
    </button>
  </div>
</template>

<script>
export default {
  name: "ImageNavigation",

  props: {
    currentImage: {
      type: Number,
      default: 1,
    },

    imageCount: {
      type: Number,
      required: true,
    },

    isFirst: {
      type: Boolean,
      default: false,
    },

    isLast: {
      type: Boolean,
      default: false,
    },
  },

  emits: ["previous", "next", "jump"],

  computed: {
    imageNumber: {
      get() {
        return this.currentImage;
      },

      set(value) {
        this.$emit("jump", value);
      },
    },
  },

  methods: {
    jumpToImage() {
      this.$emit("jump", this.imageNumber);
    },
  },
};
</script>

<style scoped>
.image-navigation-controls {
  width: 100%;
  box-sizing: border-box;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  padding: 4px 0;
}

.image-position {
  min-width: 160px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  font-weight: 500;
}

.image-number-input {
  width: 60px;
  margin-right: 0.25rem;
  box-sizing: border-box;
  text-align: center;
}

.navigation-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 36px;
  padding: 0;
}

.navigation-button .material-symbols-outlined {
  font-size: 1.8rem;
}
</style>
