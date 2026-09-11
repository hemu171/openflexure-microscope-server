<template>
  <div ref="button-menu" class="button-menu">
    <button
      class="dropdown-top uk-button uk-width-1-1 uk-position-relative uk-button-default"
      :class="{ open: isOpen }"
      type="button"
      @click="isOpen = !isOpen"
    >
      Download ...
    </button>
    <div v-show="isOpen" class="dropdown-menu ofm-close-pars ofm-opaque-element">
      <slot :close="close"></slot>
    </div>
  </div>
</template>

<script>
export default {
  name: "ButtonMenu",

  props: {},

  data() {
    return {
      isOpen: false,
    };
  },

  mounted() {
    window.addEventListener("click", this.handleClickOutside);
  },

  beforeUnmount() {
    window.removeEventListener("click", this.handleClickOutside);
  },

  methods: {
    handleClickOutside(event) {
      if (!this.$refs["button-menu"].contains(event.target)) {
        this.isOpen = false;
      }
    },
    close() {
      this.isOpen = false;
    },
  },
};
</script>

<style lang="less" scoped>
.button-menu {
  position: relative;
  margin-bottom: 4px;
}

.dropdown-top {
  margin-bottom: 0;
}

.dropdown-top.open {
  border-radius: 4px 4px 0 0;
  border-left: 1px solid #555;
  border-right: 1px solid #555;
  border-top: 1px solid #555;
}

.dropdown-menu {
  position: absolute;
  left: 0;
  right: 0;
  border-left: 1px solid #555;
  border-right: 1px solid #555;
  border-bottom: 1px solid #555;
  border-radius: 0 0 4px 4px;
  box-shadow:
    5px 3px 5px rgba(0, 0, 0, 0.3),
    -5px 3px 5px rgba(0, 0, 0, 0.3);
  max-height: 250px;
  overflow-y: auto;
  z-index: 1000;
  padding: 5px;
}
</style>
