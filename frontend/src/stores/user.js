import { defineStore } from 'pinia'
import request from '@/utils/request'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null')
  }),
  
  actions: {
    async login(username, password) {
      const formData = new URLSearchParams()
      formData.append('username', username)
      formData.append('password', password)
      
      const res = await request.post('/auth/login', formData, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
      })
      
      this.token = res.access_token
      localStorage.setItem('token', res.access_token)
      
      const userInfo = await request.get('/auth/me')
      this.user = userInfo
      localStorage.setItem('user', JSON.stringify(userInfo))
      
      return res
    },
    
    async getUserInfo() {
      const userInfo = await request.get('/auth/me')
      this.user = userInfo
      localStorage.setItem('user', JSON.stringify(userInfo))
      return userInfo
    },
    
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    }
  }
})
