import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

// Inject JWT token on every request
api.interceptors.request.use(cfg => {
  const token = localStorage.getItem('token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

// Redirect to login on 401
api.interceptors.response.use(
  res => res,
  err => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// ── Auth ───────────────────────────────────────────────────────
export const authApi = {
  register: (data) => api.post('/auth/register', data),
  login:    (data) => api.post('/auth/login', data),
  me:       ()     => api.get('/auth/me'),
}

// ── Courses ────────────────────────────────────────────────────
export const coursesApi = {
  list:    ()         => api.get('/courses/'),
  get:     (id)       => api.get(`/courses/${id}`),
  upload:  (formData) => api.post('/courses/upload', formData),
  summary: (id)       => api.get(`/courses/${id}/summary`),
  delete:  (id)       => api.delete(`/courses/${id}`),
}

// ── Quiz ───────────────────────────────────────────────────────
export const quizApi = {
  generateQcm:  (courseId, data) => api.post(`/courses/${courseId}/qcm`, data),
  generateExam: (courseId, data) => api.post(`/courses/${courseId}/exam`, data),
  get:          (quizId)         => api.get(`/quizzes/${quizId}`),
  start:        (quizId)         => api.post(`/quizzes/${quizId}/start`),
}

// ── Results ────────────────────────────────────────────────────
export const resultsApi = {
  submit:  (attemptId, data) => api.post(`/attempts/${attemptId}/submit`, data),
  get:     (resultId)        => api.get(`/results/${resultId}`),
  history: ()                => api.get('/results/history'),
}

export default api