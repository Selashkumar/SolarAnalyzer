<template>
  <Teleport to="body">
    <div class="toast-container" aria-live="polite" aria-atomic="true">
      <transition-group name="toast">
        <div
          v-for="toast in store.toasts"
          :key="toast.id"
          :class="['toast-item', `toast-${toast.type}`]"
          role="status"
        >
          <component :is="iconFor(toast.type)" :size="18" class="toast-icon" />
          <div class="toast-body">
            <div class="toast-title">{{ toast.title }}</div>
            <div v-if="toast.message" class="toast-message">{{ toast.message }}</div>
          </div>
          <button
            class="toast-close"
            @click="store.removeToast(toast.id)"
            aria-label="Dismiss notification"
          >
            <X :size="15" />
          </button>
        </div>
      </transition-group>
    </div>
  </Teleport>
</template>

<script setup>
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-vue-next'
import { useSitesStore } from '@/stores/sites'

const store = useSitesStore()

function iconFor(type) {
  if (type === 'success') return CheckCircle2
  if (type === 'error') return AlertCircle
  return Info
}
</script>

<style scoped>
.toast-container {
  position: fixed;
  bottom: 24px;
  right: 24px;
  z-index: 9999;
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 360px;
  width: calc(100vw - 32px);
  pointer-events: none;
}

.toast-item {
  pointer-events: auto;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 14px;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
}

.toast-success { border-left: 3px solid var(--score-excellent); }
.toast-success .toast-icon { color: var(--score-excellent); }

.toast-error { border-left: 3px solid var(--score-very-poor); }
.toast-error .toast-icon { color: var(--score-very-poor); }

.toast-info { border-left: 3px solid var(--accent-data); }
.toast-info .toast-icon { color: var(--accent-data); }

.toast-icon { flex-shrink: 0; margin-top: 2px; }
.toast-body { flex: 1; min-width: 0; }
.toast-title { font-size: 0.875rem; font-weight: 600; color: var(--text-primary); }
.toast-message { font-size: 0.8125rem; color: var(--text-secondary); margin-top: 2px; }

.toast-close {
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  padding: 2px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.toast-close:hover {
  color: var(--text-primary);
  background: var(--bg-elevated);
}

.toast-enter-active, .toast-leave-active {
  transition: all 0.22s ease;
}
.toast-enter-from {
  opacity: 0;
  transform: translateY(12px) scale(0.96);
}
.toast-leave-to {
  opacity: 0;
  transform: translateX(24px);
}

@media (max-width: 768px) {
  .toast-container {
    bottom: 76px;
    right: 16px;
  }
}
</style>
