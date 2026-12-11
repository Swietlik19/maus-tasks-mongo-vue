<script setup>
import { computed, ref, onMounted } from 'vue'

const todos = ref([])
const rewards = ref([])
const newTitle = ref('')
const newTaskComplexity = ref('Medium')
const API_URL = 'http://localhost:8001'
const userName = ref('')
const titleError = ref('')
const crystalsCount = ref(0)

const shieldDone = `<svg viewBox="0 0 18 20" xmlns="http://www.w3.org/2000/svg">
                      <path d="M9 1 L17 4 L17 11 Q17 17 9 19 Q1 17 1 11 L1 4 Z" fill="#3a7830" stroke="#5ab040" stroke-width="1.2"/>
                      <polyline points="5,10 8,13 13,7" stroke="#90e060" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>`
const shieldEmpty = ` <svg viewBox="0 0 18 20" xmlns="http://www.w3.org/2000/svg">
                      <path d="M9 1 L17 4 L17 11 Q17 17 9 19 Q1 17 1 11 L1 4 Z" fill="rgba(160,100,20,0.1)" stroke="#a07030" stroke-width="1.2"/>
                      <path d="M9 3 L15 5.5 L15 11 Q15 15.5 9 17.5 Q3 15.5 3 11 L3 5.5 Z" fill="none" stroke="rgba(160,100,20,0.3)" stroke-width="0.5"/>
                    </svg>`

const toastMessage = ref('')
const isToastVisible = ref(false)

// For a auth form
const isFormVisible = ref(false)
const formMode = ref('login')
const loginName = ref('')
const loginPassword = ref('')
const registerName = ref('')
const registerEmail = ref('')
const registerPassword = ref('')
const registerPasswordRepeat = ref('')
const registerErrors = ref({})
const formMessage = ref('')

const registerErrorMessages = {
  username: {
    string_too_short: 'Your name needs at least 3 characters',
    string_too_long: 'Keep your name within 30 characters',
    string_pattern_mismatch: 'Use Latin letters, numbers or underscores',
    missing: 'Choose your adventurer name',
  },
  email: {
    value_error: 'Check your raven address',
    missing: 'Your raven needs an address',
  },
  password: {
    string_too_short: 'Your secret is too short',
    string_too_long: 'Your secret is too long',
    missing: 'Choose a secret password',
  },
}

const formTitle = computed(() =>
  formMode.value === 'login' ? 'Return to your quest' : 'Begin your adventure'
)

async function addTask() {
  titleError.value = ''

  if (!newTitle.value.trim()) {
    toastMessage.value = 'An empty scroll holds no quest. Give your deed a name! 🪶📜'
    showToast()
    return
  }

  try {
    const res = await fetch(`${API_URL}/todos`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: newTitle.value, complexity: newTaskComplexity.value, done: false })
    })

    if (res.status === 422) {
      const data = await res.json()

      const error = data.detail.find(
        item => item.loc[0] === 'body' && item.loc[1] === 'title'
      )

      if (error) {
        const messages = {
          string_too_short:
            'An unnamed quest cannot enter the chronicles. Give it a name! 🪶',
          string_too_long:
            'Even enchanted parchment has its limits. Keep your quest name within 80 characters. 📜'
        }

        titleError.value =
          messages[error.type] ?? 'Revise your quest name, adventurer. 🔮'

        return
      }
    }

    if (!res.ok) {
      throw new Error(`Adding failed: ${res.status}`)
    }
  } catch(error) {
    console.log(error)
    toastMessage.value = 'Magic resists! The quill cannot inscribe your quest. 🪶💥'
    showToast()
    return
  }

  // The server confirmed creation — clear the input field
  newTitle.value = ''

  try {
    await loadTodos()
    toastMessage.value = 'By the light of the candle, a new deed has been recorded. 🪶📜'
  } catch(error) {
    console.error(error)
    toastMessage.value = 'A new deed has been recorded, but the list could not be refreshed.'
  }

  showToast()
}

async function deleteTask(id) {
  try {
    const res = await fetch(`${API_URL}/todos/${id}`, {
      method: 'DELETE',
      credentials: 'include',
    })

    if (!res.ok) {
      throw new Error(`Delete failed: ${res.status}`)
    }
  } catch(error) {
    console.log(error)
    toastMessage.value = 'Magic resists! The task clings to the parchment. 📜💥'
    showToast()
    return
  }

  try {
    await loadTodos()
    toastMessage.value = 'The magic dissipates. The task has vanished from the scroll. ⚱️'
  } catch(error) {
    console.error(error)
    toastMessage.value = 'The task has vanished from the scroll, but the list could not be refreshed.'
  }

  showToast()
}

async function toggleStatus(todo) {
  try {
    const res = await fetch(`${API_URL}/todos/${todo._id}`, {
      method: 'PATCH',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ done: !todo.done })
    })

    if (!res.ok) {
      throw new Error(`Status update failed: ${res.status}`)
    }

  } catch(error) {
    console.log(error)
    toastMessage.value = 'The runes refuse to shift. Could not update task status. 🔮🔒'
    showToast()
    return
  }

  try {
    await loadTodos()
    toastMessage.value = 'The ledger is updated. 🪶📜'
  } catch(error) {
    console.error(error)
    toastMessage.value = 'The ledger is updated, but the list could not be refreshed.'
  }

  showToast()
}

async function loadTodos () {
  const res = await fetch(`${API_URL}/todos`, {
    credentials: 'include',
  })

  if (!res.ok) {
    throw new Error(`Load failed: ${res.status}`)
  }
  [todos.value, crystalsCount.value] = await res.json()
}

async function loadRewards () {
  const res = await fetch(`${API_URL}/rewards`)

  if (!res.ok) {
    throw new Error(`Load failed: ${res.status}`)
  }
  rewards.value = await res.json()
}

async function loadUser () {
  const res = await fetch(`${API_URL}/auth/me`,{
    credentials: 'include',
  })

  if (res.status === 401) {
    userName.value = ''
    return
  }

  if (!res.ok) {
    throw new Error(`Load failed: ${res.status}`)
  }

  const user = await res.json()
  userName.value = user.username
}

function showToast() {
  isToastVisible.value = true
  setTimeout(() => {isToastVisible.value = false}, 5000)
}

// Form functions
function openForm() {
  isFormVisible.value = true
}

function closeForm() {
  isFormVisible.value = false
}

function switchMode(nextMode) {
  formMode.value = nextMode
  formMessage.value = ''
}

function resetLoginForm() {
  loginName.value = ''
  loginPassword.value = ''
}

function resetRegisterForm() {
  registerName.value = ''
  registerEmail.value = ''
  registerPassword.value = ''
  registerPasswordRepeat.value = ''
  registerErrors.value = {}
}

async function submitLogin() {
  formMessage.value = ''
  try {
    const res = await fetch(
      `${API_URL}/auth/login`,
      {
        method: 'POST',
        credentials: 'include',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          username: loginName.value,
          password: loginPassword.value
        })
      }
    )

    if (res.status === 401) {
      const data = await res.json()
      const error = data.detail
      formMessage.value = data.detail
      return
    }

    if (!res.ok) {
      throw new Error(`Login failed: ${res.status}`)
    }

    const data = await res.json()
    userName.value = data.user.username
  } catch(error) {
    console.log(error)
    toastMessage.value = 'The enchanted gates will not open. Please try logging in again. 🔮🔒'
    showToast()
    return
  }

  formMessage.value = `Login submitted for ${loginName.value}`
  resetLoginForm()
  closeForm()

  try {
    await loadTodos()
    toastMessage.value = 'The task list is updated. 🪶📜'
  } catch(error) {
    console.error(error)
    toastMessage.value = 'The task list could not be refreshed.'
  }
}

async function submitRegister() {
  formMessage.value = ''
  registerErrors.value = {}

  if (registerPassword.value !== registerPasswordRepeat.value) {
    formMessage.value = 'Passwords do not match.'
    return
  }

  try {
    const res = await fetch(
      `${API_URL}/auth/register`,
      {
        method: 'POST',

        headers: {
          'Content-Type': 'application/json'
        },

        body: JSON.stringify({
          username: registerName.value,
          email: registerEmail.value,
          password: registerPassword.value
        })
      }
    )

    if (res.status === 422) {
      const data = await res.json()
      const errors = {}

      for (const error of data.detail) {
        const field = error.loc[1]
        const messages = registerErrorMessages[field]

        if (!messages) continue

        if (!errors[field]) {
          errors[field] =
            messages[error.type] ?? 'Please check this field.'
        }
      }

      registerErrors.value = errors
      return
    }


    if (!res.ok) {
      throw new Error(`Registration failed: ${res.status}`)
    }

    const data = await res.json()

    userName.value = data.username
    formMessage.value = 'Account created!'
    resetRegisterForm()
    closeForm()
  } catch(error) {
    console.error(error)
    toastMessage.value = 'The registration failed.'
    showToast()
  }
}

onMounted(async () => {
  await loadUser()
  if (userName.value) {
    await loadTodos()
  }
  await loadRewards()
})
</script>

<template>
  <div class="app">

    <div class="wood-frame">
      <div class="parchment">

        <!-- HEADER SCENE -->
        <header class="header-scene">
          <!-- <div class="lantern">🏮</div> -->
          <button @click="openForm()" class="potion" style="top:8px;right:12px"><span>{{ userName }}</span> 🧪</button>
        </header>


        <!-- MAIN LAYOUT -->
        <main class="main-layout">
          <div class="quests-col">

            <!-- Add form -->
            <div class="add-form">
              <span class="quest-bullet-add">◈</span>
              <span>
                <input
                  class="add-input"
                  @keyup.enter="addTask"
                  v-model.trim="newTitle"
                  :aria-invalid="Boolean(titleError)"
                  aria-describedby="title-error"
                  placeholder="Write a new task..."
                  maxlength="80"
                >
                <span v-if="titleError" class="field-error">
                  {{ titleError }}
                </span>
              </span>
              <select v-model="newTaskComplexity" name="complexity" id="complexity">
                <option value="Low">Low</option>
                <option value="Medium">Medium</option>
                <option value="High">High</option>
              </select>
              <button class="add-btn" @click="addTask">ADD</button>
            </div>

            <ul class="quest-list">
              <li v-for="todo in todos" :key="todo._id">
                <div class="quest-item">
                  <div class="check-shield" :title="todo.done ? 'Cancel' : 'Make'">
                    <div v-html="todo.done ? shieldDone : shieldEmpty" @click="toggleStatus(todo)"></div>
                  </div>
                  <span class="quest-label" :class="todo.done ? 'done' : ''" @click="toggleStatus(todo)">{{ todo.title }}</span>
                  <span class="quest-crystal">💎 {{ todo.crystals }}</span>
                  <button class="del-btn" @click="deleteTask(todo._id)" title="Delete">X</button>
                </div>
              </li>
            </ul>
          </div>

          <!-- SIDEBAR -->
          <div class="sidebar">
            <div class="side-panel">
              <div class="side-panel-title">MY PROGRESS</div>
              <div class="progress-nums" id="progressNums">0 <span>/ 0</span></div>
              <div class="prog-bar-outer">
                <div class="prog-bar-inner" id="progressBar" style="width:0%"></div>
              </div>
              <div class="dragon-display">
                <span class="dragon-emoji" id="dragonEmoji">🥚</span>
                <span class="dragon-caption" id="dragonCaption">Complete quests<br>to hatch a dragon!</span>
              </div>

              <div class="side-panel-title">MAGIC CRYSTALS</div>
              <div class="crystal-big">
                <span class="crystal-icon-big">💎</span>
                <span class="crystal-count" id="crystalCount">{{ crystalsCount }}</span>
              </div>
            </div>

            <div class="side-panel">
              <div class="side-panel-title">REWARDS</div>
              <ul class="reward-list">
                <li v-for="reward in rewards" class="reward-row" :key="reward._id">
                  <span class="reward-icon">{{ reward.icon }}</span>
                  <span class="reward-name">{{ reward.name }}</span>
                  <button class="reward-buy" id="btn-roll" :disabled="crystalsCount < reward.cost">💎 {{ reward.cost }}</button>
                </li>
              </ul>
            </div>
          </div>
        </main>

        <!-- BOTTOM SCENE -->
        <footer class="bottom-scene">
          <!-- <div class="mouse-warrior">🐭</div> -->
          <div class="mouse-warrior">
            <img src="./assets/img/maus.png" class="maus" width="250" alt="">
          </div>
          <!-- <div class="bottom-center">
            <div class="collect-text">Collect magic crystals for precious rewards!</div>
            <div class="reward-strip">
              <div class="reward-strip-item">🐉 Buy a Dragon! <span class="reward-strip-cost">💎 20</span></div>
              <div class="reward-strip-item">🍰 Sweet Roll <span class="reward-strip-cost">💎 3</span></div>
              <div class="reward-strip-item">⚔️ Blade of Confidence <span class="reward-strip-cost">💎 +5</span></div>
            </div>
          </div> -->
          <div class="bottom-right">
            <img src="./assets/img/drachen.png" class="drachen" width="150" alt="">
          </div>
        </footer>
      </div>
    </div>

    <div class="toast" :class="{ show: isToastVisible}">{{ toastMessage }}</div>

    <div class="form-wrap" id="auth-form" :class="{ visible: isFormVisible }">
      <div class="background-overlay"></div>

      <section class="auth-card" aria-label="Authentication">
        <button class="auth-close" type="button" aria-label="Close authentication form" title="Close" @click="closeForm">
          <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="m7 7 10 10M17 7 7 17" />
          </svg>
        </button>
        <div class="top-rune">᛭</div>

        <header class="brand">
          <h2>Chronicles of Maus</h2>
          <div class="quest-ribbon">
            <span>❧</span>
            <strong>Epic Task Quest</strong>
            <span>❧</span>
          </div>
          <p>{{ formTitle }}</p>
        </header>

        <div class="tabs" role="tablist" aria-label="Authentication mode">
          <button type="button" class="tab" :class="{ active: formMode === 'login' }" @click="switchMode('login')">
            Log In
          </button>
          <button type="button" class="tab" :class="{ active: formMode === 'register' }" @click="switchMode('register')">
            Register
          </button>
        </div>

        <form v-if="formMode === 'login'" class="auth-form" @submit.prevent="submitLogin">
          <label class="field">
            <span class="field-icon">♟</span>
            <input v-model="loginName" type="text" placeholder="Email or Username" autocomplete="username" required />
          </label>

          <label class="field">
            <span class="field-icon">♜</span>
            <input v-model="loginPassword" type="password" placeholder="Password" autocomplete="current-password" required />
          </label>

          <button class="primary-button" type="submit">Log In</button>
          <button class="text-button" type="button">Forgot Password?</button>
        </form>

        <form v-else class="auth-form" @submit.prevent="submitRegister">
          <label class="field">
            <span class="field-icon">♟</span>
            <input v-model="registerName" type="text" placeholder="Username" autocomplete="username" required />
          </label>
          <span v-if="registerErrors.username" class="field-error">
            {{ registerErrors.username }}
          </span>

          <label class="field">
            <span class="field-icon">✉</span>
            <input v-model="registerEmail" type="text" placeholder="Email" autocomplete="email" required />
          </label>
          <span v-if="registerErrors.email" class="field-error">
            {{ registerErrors.email }}
          </span>

          <label class="field">
            <span class="field-icon">♜</span>
            <input v-model="registerPassword" type="password" placeholder="Password" autocomplete="new-password" required />
          </label>
          <span v-if="registerErrors.password" class="field-error">
            {{ registerErrors.password }}
          </span>

          <label class="field">
            <span class="field-icon">♜</span>
            <input v-model="registerPasswordRepeat" type="password" placeholder="Repeat password" autocomplete="new-password" required />
          </label>

          <button class="primary-button" type="submit">Create Account</button>
        </form>

        <p v-if="formMessage" class="message">{{ formMessage }}</p>
        <div class="bottom-rune">᛭</div>
      </section>
    </div>
  </div>
</template>

<style scoped>

</style>
