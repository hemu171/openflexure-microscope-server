<template>
  <div class="uk-card">
    <div class="uk-card-body">
      <!-- Thumbnail -->
      <div class="uk-card-media-top">
        <div class="view-image uk-padding-remove uk-height-1-1">
          <img
            class="thumbnail-fit"
            :src="thumbnailPath"
            onerror="this.src = '/titleiconpink.svg'"
          />
        </div>
      </div>

      <h3 class="uk-card-title card-title">{{ timelapseData.name }}</h3>

      <div class="button-container">
        <div class="uk-button-group card-buttons">
          <action-button
            class="uk-width-1-1"
            thing="timelapse"
            action="download_zip"
            submit-label="Download All"
            :can-terminate="false"
            :submit-data="{ name: timelapseData.name }"
            :button-primary="true"
            @response="downloadZipFile"
            @error="modalError"
          />
        </div>

        <button class="uk-button uk-button-default uk-width-1-1" @click="deleteTimelapse">
          Delete
        </button>
      </div>

      <!-- Info -->
      <div class="scan-info">
        <ul>
          <li>{{ timelapseData.number_of_images || "?" }} images</li>
          <li>Created: {{ formatDate(timelapseData.created) }}</li>
          <li>Duration: {{ formatDuration(timelapseData.duration) }}</li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script>
import axios from "axios";
import actionButton from "../../labThingsComponents/actionButton.vue";

export default {
  name: "TimelapseCard",

  components: {
    actionButton,
  },

  props: {
    timelapseData: {
      type: Object,
      required: true,
    },
    timelapsesUri: {
      type: String,
      required: true,
    },
  },

  emits: ["update-requested"],

  computed: {
    thumbnailPath() {
      if (!this.timelapseData.thumbnail) {
        return "/titleiconpink.svg";
      }
      if (this.timelapseData.thumbnail.includes("thumbnail")) {
        return `${this.$store.getters.baseUri}/data/video_recorder/${this.timelapseData.name}/${this.timelapseData.thumbnail}`;
      }
      return `${this.$store.getters.baseUri}/data/timelapse/${this.timelapseData.name}/${this.timelapseData.thumbnail}`;
    },
  },

  methods: {
    formatDate(timestamp) {
      if (!timestamp) return "Unknown";

      let d = new Date(timestamp * 1000);
      let yyyy = d.getFullYear();
      let mm = d.getMonth() + 1;
      let dd = d.getDate();
      let HH = d.getHours().toString().padStart(2, "0");
      let MM = d.getMinutes().toString().padStart(2, "0");

      return `${HH}:${MM} ${dd}/${mm}/${yyyy}`;
    },

    formatDuration(duration) {
      if (!duration || isNaN(duration)) return "Not known";

      const h = Math.floor(duration / 3600);
      const m = Math.floor((duration % 3600) / 60);
      const s = Math.floor(duration % 60);

      const m_pad = String(m).padStart(2, "0");
      const s_pad = String(s).padStart(2, "0");

      if (h > 0) return `${h}h ${m_pad}m ${s_pad}s`;
      if (m > 0) return `${m_pad}m ${s_pad}s`;
      return `${s_pad}s`;
    },

    async deleteTimelapse() {
      try {
        await this.modalConfirm(`Are you sure you want to delete ${this.timelapseData.name}?`);

        await axios.delete(`${this.timelapsesUri}/${this.timelapseData.name}`);

        this.$emit("update-requested");
        this.modalNotify(`Deleted ${this.timelapseData.name}`);
      } catch (e) {
        if (e) this.modalError(e);
      }
    },

    async downloadZipFile(response) {
      const name = response.input.name;
      const filename = `${name}_images.zip`;
      const url = response.output.href;

      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", filename);
      document.body.appendChild(link);
      link.click();
    },
  },
};
</script>

<style scoped>
ul {
  display: block;
  text-align: center;
  list-style-type: none;
  margin: 5px 0px 10px 0px;
  padding: 0;
}

.card-buttons {
  width: 100%;
}

.card-title {
  text-align: center;
}
</style>
