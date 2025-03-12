<template>
  <v-menu
    v-model="show_menu"
    :disabled="disabled"
    offset-y
    :close-on-content-click="close_on_content_click"
    :open-on-click="open_on_click"
    :persistent="persistent"
  >
    <template v-slot:activator="{ on }">
      <jupyter-widget :widget="activator" @click.native="on.click"></jupyter-widget>
    </template>
    <v-list v-for="(element, index) in children" :key="index" style="padding: 0;">
      <jupyter-widget :widget="element" :style="style"></jupyter-widget>
    </v-list>
  </v-menu>
</template>

<script>
export default {
  data() {
    return {
      show_menu: false,
      disabled: false,
      close_on_content_click: true,
      open_on_click: true,
      persistent: false,
    }
  }
}
</script>
