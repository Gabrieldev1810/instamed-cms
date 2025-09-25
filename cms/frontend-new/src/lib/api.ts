// API Service for InstaMed CMS Authentication
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8003'

interface LoginRequest {
  email: string
  password: string
}

interface LoginResponse {
  success: boolean
  message: string
  token?: string
  user?: {
    id: number
    email: string
    first_name: string
    last_name: string
    role: string
    full_name: string
  }
}

interface ApiResponse<T> {
  success: boolean
  data?: T
  error?: string
}

class ApiService {
  private token: string | null = null

  constructor() {
    // Load token from localStorage on initialization
    this.token = localStorage.getItem('auth_token')
  }

  private getAuthHeaders() {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
    }
    
    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`
    }
    
    return headers
  }

  async login(credentials: LoginRequest): Promise<LoginResponse> {
    try {
      console.log('🔐 Attempting login for:', credentials.email)
      
      const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(credentials),
      })

      console.log('📡 Login response status:', response.status)
      
      if (!response.ok) {
        const errorData = await response.text()
        console.error('❌ Login failed:', errorData)
        return {
          success: false,
          message: `Login failed: ${response.status} ${response.statusText}`,
        }
      }

      const data = await response.json()
      console.log('📡 Login response data:', data)

      if (data.success && data.token) {
        this.token = data.token
        localStorage.setItem('auth_token', data.token)
        localStorage.setItem('user_info', JSON.stringify(data.user))
        console.log('✅ Login successful, token stored')
        
        return data
      }

      return {
        success: false,
        message: data.message || 'Login failed - no token received',
      }
    } catch (error) {
      console.error('❌ Login error:', error)
      return {
        success: false,
        message: 'Network error. Please check your connection.',
      }
    }
  }

  async logout() {
    this.token = null
    localStorage.removeItem('auth_token')
    localStorage.removeItem('user_info')
  }

  async verifyToken(): Promise<{ valid: boolean; user?: any }> {
    if (!this.token) {
      return { valid: false }
    }

    try {
      console.log('🔍 Verifying JWT token with server...')
      const response = await fetch(`${API_BASE_URL}/api/auth/verify`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ token: this.token }),
      })

      if (response.status === 401) {
        console.log('❌ Token verification failed - 401 Unauthorized')
        this.logout()
        return { valid: false }
      }

      const data = await response.json()
      console.log('✅ Token verification result:', data)
      if (data.valid && data.user) {
        return { valid: true, user: data.user }
      } else {
        console.log('❌ Token is invalid or expired')
        return { valid: false }
      }
    } catch (error) {
      console.error('❌ Token verification error:', error)
      return { valid: false }
    }
  }

  async testConnection(): Promise<{ success: boolean; error?: string }> {
    try {
      console.log(`🧪 Testing connection to: ${API_BASE_URL}/api/health`)
      
      const response = await fetch(`${API_BASE_URL}/api/health`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
        signal: AbortSignal.timeout(10000), // 10 second timeout
      })

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`)
      }

      const data = await response.json()
      console.log('✅ Connection test successful:', data)
      
      return { success: true }
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Unknown error'
      console.error('❌ Connection test failed:', errorMessage)
      return { success: false, error: errorMessage }
    }
  }

  async getConversations(params: {
    page?: number
    limit?: number
    search?: string
    type?: string
    archived?: boolean
  }): Promise<any> {
    const searchParams = new URLSearchParams()
    
    if (params.page) searchParams.set('page', params.page.toString())
    if (params.limit) searchParams.set('limit', params.limit.toString())
    if (params.search) searchParams.set('search', params.search)
    if (params.type) searchParams.set('type', params.type)
    if (params.archived !== undefined) searchParams.set('archived', params.archived.toString())

    console.log(`🔗 Making API request to: ${API_BASE_URL}/api/conversations?${searchParams}`)
    
    const response = await fetch(`${API_BASE_URL}/api/conversations?${searchParams}`, {
      headers: this.getAuthHeaders(),
    })

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`)
    }

    return response.json()
  }

  async getAnalytics(): Promise<any> {
    const response = await fetch(`${API_BASE_URL}/api/analytics/dashboard`, {
      headers: this.getAuthHeaders(),
    })

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`)
    }

    return response.json()
  }

  isAuthenticated(): boolean {
    return !!this.token
  }

  getStoredUser(): any {
    try {
      const userInfo = localStorage.getItem('user_info')
      return userInfo ? JSON.parse(userInfo) : null
    } catch {
      return null
    }
  }

  // Admin User Management Methods
  async createAdminUser(userData: {
    email: string
    password: string
    first_name: string
    last_name: string
    role: string
  }): Promise<any> {
    try {
      console.log('👤 Creating new admin user:', userData.email)
      
      const response = await fetch(`${API_BASE_URL}/api/admin/users`, {
        method: 'POST',
        headers: this.getAuthHeaders(),
        body: JSON.stringify(userData),
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || `HTTP ${response.status}: ${response.statusText}`)
      }

      const data = await response.json()
      console.log('✅ Admin user created successfully:', data)
      return data
    } catch (error) {
      console.error('❌ Error creating admin user:', error)
      throw error
    }
  }

  async getAdminUsers(): Promise<any> {
    try {
      console.log('📋 Fetching admin users list...')
      
      const response = await fetch(`${API_BASE_URL}/api/admin/users`, {
        headers: this.getAuthHeaders(),
      })

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`)
      }

      const data = await response.json()
      console.log(`✅ Retrieved ${data.users?.length || 0} admin users`)
      return data
    } catch (error) {
      console.error('❌ Error fetching admin users:', error)
      throw error
    }
  }
}

// Create and export a singleton instance
export const apiService = new ApiService()
export default apiService