<script setup>
import axios from 'axios'
import { ref } from 'vue'
import QrcodeVue from 'qrcode.vue'

const totpUrl = ref('')
const key = ref('')
const status = ref('')

async function onGenerateClick() {
  const r = await axios.post('/api/profile/refresh-totp/')
  totpUrl.value = r.data.url
  status.value = ''
}

async function checkKey() {
  const r = await axios.post('/api/profile/validate-totp/', { key: key.value })
  status.value = r.data.status === 'ok' ? 'Подтверждено (доступ открыт на 30 сек.)' : 'Неверный код'
}
</script>

<template>
  <div class="py-3">
    <section class="card mx-auto align-items-center gap-3 p-4 shadow-sm" style="max-width: 28rem">
      <h1 class="page-title mb-0 text-center">Двухфакторное подтверждение</h1>
      <p class="text-muted small text-center mb-0">
        Требуется для редактирования остатков и цен на складе.
      </p>
      <button type="button" class="btn btn-primary" @click="onGenerateClick">
        Сгенерировать QR-код
      </button>
      <QrcodeVue v-if="totpUrl" :size="220" :value="totpUrl" />

      <form class="text-center w-100" @submit.prevent="checkKey">
        <label for="totp-code" class="form-label">Код из приложения</label>
        <div class="d-flex justify-content-center gap-2">
          <input
            id="totp-code"
            v-model="key"
            type="text"
            class="form-control"
            style="max-width: 10rem"
            required
          />
          <button class="btn btn-success">Проверить</button>
        </div>
      </form>
      <p v-if="status" class="mb-0 fw-semibold text-center">{{ status }}</p>
    </section>
  </div>
</template>