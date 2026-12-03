<template>
  <div class="card">
    <div class="card-body">
      <h3 class="card-title">{{ title }}</h3>
      <p v-if="subtitle" class="card-subtitle">{{ subtitle }}</p>
      <slot />
    </div>
    <div v-if="$slots.actions" class="card-actions">
      <slot name="actions" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
})
</script>

<style scoped>
.card {
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e5e5e7;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0,0,0,.05);
}

.card-title {
  margin: 0 0 8px 0;
  font-size: 18px;
  font-weight: 600;
  color: #1d1d1f;
}

.card-subtitle {
  margin: 0 0 16px 0;
  font-size: 14px;
  color: #6e6e73;
}

.card-actions {
  display: flex;
  gap: 8px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #f5f5f7;
}
</style>