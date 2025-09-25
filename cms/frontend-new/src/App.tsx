import React, { useState, useEffect } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Badge } from "@/components/ui/badge"
import { 
  Select, 
  SelectContent, 
  SelectItem, 
  SelectTrigger, 
  SelectValue 
} from "@/components/ui/select"
import { 
  Table, 
  TableBody, 
  TableCell, 
  TableHead, 
  TableHeader, 
  TableRow 
} from "@/components/ui/table"
import { MessageCircle, Users, Clock, TrendingUp, Search, Download, Eye, MoreHorizontal, LogOut, Settings, UserCog } from 'lucide-react'
import { AuthLogin } from '@/components/AuthLogin'
import AdminUserManagement from '@/components/AdminUserManagement'
import { apiService } from '@/lib/api'

interface Message {
  r: string // "1" for user, "2" for assistant
  m: string // message content
}

interface Conversation {
  id: number
  id_ses: string
  sid: string
  cid?: string
  type: string // 'web' or 'phone'
  lang: string
  user_name?: string
  user_email?: string
  user_phone?: string
  user_purpose?: string
  preferred_date?: string
  preferred_time?: string
  dt_inserted: string
  archived: boolean
  inactive: boolean
  email_confirmation_sent: boolean
  user_details_extracted: boolean
  msg?: Message[]
  r_sid?: string
  r_url?: string
  tr_text?: string
  calendar_event_id?: string
}

interface ApiResponse {
  conversations: Conversation[]
  total: number
  page: number
  limit: number
  total_pages: number
}

// API Configuration  
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8003'

export default function App() {
  // Authentication state
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [authLoading, setAuthLoading] = useState(true)
  const [currentUser, setCurrentUser] = useState<any>(null)
  
  // Navigation state
  const [activeTab, setActiveTab] = useState<'dashboard' | 'admin-users'>('dashboard')
  
  // Existing state
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState('All Status')
  const [typeFilter, setTypeFilter] = useState('All Types')
  const [selectedConversation, setSelectedConversation] = useState<Conversation | null>(null)
  const [connectionStatus, setConnectionStatus] = useState<'testing' | 'connected' | 'failed'>('testing')
  const [totalConversations, setTotalConversations] = useState(0)
  const [currentPage, setCurrentPage] = useState(1)
  const [analytics, setAnalytics] = useState({
    total_conversations: 0,
    today_conversations: 0,
    total_appointments: 0,
    avg_response_time: '2.4m',
    resolution_rate: '94.2%'
  })

  // Check for existing authentication session
  useEffect(() => {
    const checkAuth = async () => {
      if (apiService.isAuthenticated()) {
        // Verify the token is still valid
        const verification = await apiService.verifyToken()
        if (verification.valid) {
          setIsAuthenticated(true)
          setCurrentUser(verification.user)
        } else {
          // Token expired or invalid
          await apiService.logout()
          setIsAuthenticated(false)
        }
      }
      setAuthLoading(false)
    }
    
    checkAuth()
  }, [])

  // Authentication handlers
  const handleLogin = (user: any) => {
    setIsAuthenticated(true)
    setCurrentUser(user)
    console.log('✅ User authenticated:', user)
  }

  const handleLogout = async () => {
    await apiService.logout()
    setIsAuthenticated(false)
    setCurrentUser(null)
    console.log('👋 User logged out')
  }

  // Test API connection - only after authentication check is complete
  useEffect(() => {
    if (!authLoading) {
      const testConnection = async () => {
        console.log('🔍 Testing API connection after auth check...')
        const result = await apiService.testConnection()
        
        if (result.success) {
          console.log('✅ API server is accessible')
          setConnectionStatus('connected')
        } else {
          console.error('❌ API server not accessible:', result.error)
          setConnectionStatus('failed')
          setError(`Cannot connect to API server: ${result.error}`)
        }
      }
      
      testConnection()
    }
  }, [authLoading])

  // Fetch conversations from API
  const fetchConversations = async () => {
    try {
      setLoading(true)
      setError(null)
      setConnectionStatus('testing')
      
      console.log(`🔗 Attempting to connect to: ${API_BASE_URL}`)
      
      const params: any = {
        page: currentPage,
        limit: 20
      }
      
      if (searchTerm) params.search = searchTerm
      if (typeFilter !== 'All Types') params.type = typeFilter.toLowerCase()
      if (statusFilter === 'Archived') params.archived = true
      else if (statusFilter === 'Active') params.archived = false

      const response = await apiService.getConversations(params)
      
      console.log('📊 Conversation API Response:', response)
      console.log('📊 Conversations array:', response.conversations)
      console.log('📊 Is conversations array?', Array.isArray(response.conversations))
      
      setConversations(response.conversations || [])
      setTotalConversations(response.total || 0)
      setConnectionStatus('connected')
      console.log(`✅ Successfully connected to API. Found ${response.conversations?.length || 0} conversations`)
      
    } catch (err) {
      console.error('❌ API connection failed:', err)
      setError(`Failed to connect to API server at ${API_BASE_URL}. ${err instanceof Error ? err.message : 'Unknown error'}`)
      setConnectionStatus('failed')
      
      // Fallback to mock data if API fails
      const mockData: Conversation[] = [
        {
          id: 1,
          id_ses: 'conv_001',
          sid: 'sys_001',
          type: 'web',
          lang: 'fil-PH',
          user_name: 'John Doe',
          user_email: 'john@example.com',
          user_phone: '+1234567890',
          user_purpose: 'Prescription inquiry',
          dt_inserted: new Date().toISOString(),
          archived: false,
          inactive: false,
          email_confirmation_sent: true,
          user_details_extracted: true,
          msg: [
            { r: '1', m: 'I need help with my prescription' },
            { r: '2', m: 'I can help you with that. What medication are you looking for?' }
          ]
        },
        {
          id: 2,
          id_ses: 'conv_002',
          sid: 'sys_002',
          type: 'phone',
          lang: 'fil-PH',
          user_name: 'Maria Santos',
          user_email: 'maria@example.com',
          user_phone: '+1234567891',
          user_purpose: 'Appointment scheduling',
          dt_inserted: new Date(Date.now() - 3600000).toISOString(),
          archived: false,
          inactive: false,
          email_confirmation_sent: false,
          user_details_extracted: true,
          msg: [
            { r: '1', m: 'When is my next appointment?' },
            { r: '2', m: 'Let me check your schedule for you.' }
          ]
        }
      ]
      
      setConversations(mockData)
      setTotalConversations(mockData.length)
    } finally {
      setLoading(false)
    }
  }

  // Fetch analytics data
  const fetchAnalytics = async () => {
    try {
      const data = await apiService.getAnalytics()
      setAnalytics(data)
    } catch (err) {
      console.error('Error fetching analytics:', err)
      // Keep default values if API fails
    }
  }

  // Initial data load - only after authentication is verified
  useEffect(() => {
    if (!authLoading && isAuthenticated) {
      console.log('🚀 Authentication verified, loading dashboard data...')
      fetchConversations()
      fetchAnalytics()
    }
  }, [currentPage, authLoading, isAuthenticated])

  // Search and filter effects - only when authenticated
  useEffect(() => {
    if (!authLoading && isAuthenticated) {
      const delayedFetch = setTimeout(() => {
        if (currentPage === 1) {
          fetchConversations()
        } else {
          setCurrentPage(1) // This will trigger fetchConversations via the above useEffect
        }
      }, 500) // Debounce search

      return () => clearTimeout(delayedFetch)
    }
  }, [searchTerm, statusFilter, typeFilter, authLoading, isAuthenticated])

  const getStatusColor = (conversation: Conversation) => {
    if (conversation.archived) {
      return 'bg-gray-100 text-gray-800 hover:bg-gray-200' // Archived
    }
    if (conversation.user_details_extracted && conversation.email_confirmation_sent) {
      return 'bg-blue-100 text-blue-800 hover:bg-blue-200' // Completed
    }
    if (conversation.user_details_extracted) {
      return 'bg-yellow-100 text-yellow-800 hover:bg-yellow-200' // Pending
    }
    return 'bg-green-100 text-green-800 hover:bg-green-200' // Active
  }

  const getStatusLabel = (conversation: Conversation) => {
    if (conversation.archived) return 'Archived'
    if (conversation.user_details_extracted && conversation.email_confirmation_sent) return 'Completed'
    if (conversation.user_details_extracted) return 'Pending'
    return 'Active'
  }

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'web':
        return 'bg-blue-100 text-blue-800 hover:bg-blue-200'
      case 'phone':
        return 'bg-green-100 text-green-800 hover:bg-green-200'
      default:
        return 'bg-gray-100 text-gray-800 hover:bg-gray-200'
    }
  }

  const formatDateTime = (dateString: string) => {
    const date = new Date(dateString)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60))
    const diffDays = Math.floor(diffHours / 24)

    if (diffHours < 1) {
      const diffMinutes = Math.floor(diffMs / (1000 * 60))
      return `${diffMinutes} minutes ago`
    } else if (diffHours < 24) {
      return `${diffHours} hours ago`
    } else if (diffDays < 7) {
      return `${diffDays} days ago`
    } else {
      return date.toLocaleDateString()
    }
  }

  const getMessageCount = (conversation: Conversation) => {
    return conversation.msg ? conversation.msg.length : 0
  }

  const filteredConversations = conversations // API handles filtering server-side

  const exportToCSV = () => {
    const headers = [
      'Conversation ID', 
      'User Name', 
      'Email', 
      'Phone', 
      'Purpose', 
      'Messages', 
      'Date Created'
    ]
    
    const csvContent = [
      headers.join(','),
      ...filteredConversations.map(conv => [
        conv.id_ses,
        `"${conv.user_name || 'Anonymous'}"`,
        `"${conv.user_email || ''}"`,
        `"${conv.user_phone || ''}"`,
        `"${conv.user_purpose || ''}"`,
        Array.isArray(conv.msg) ? conv.msg.length : 0,
        `"${new Date(conv.dt_inserted).toLocaleString()}"`
      ].join(','))
    ].join('\n')

    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
    const link = document.createElement('a')
    const url = URL.createObjectURL(blob)
    link.setAttribute('href', url)
    link.setAttribute('download', `chat-conversations-${new Date().toISOString().split('T')[0]}.csv`)
    link.style.visibility = 'hidden'
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  }

  // Calculate statistics from current data
  const activeChats = conversations.filter(c => !c.archived && !c.user_details_extracted).length
  const completedChats = conversations.filter(c => c.user_details_extracted && c.email_confirmation_sent).length
  const pendingChats = conversations.filter(c => c.user_details_extracted && !c.email_confirmation_sent).length

  // Show loading while checking authentication
  if (authLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="flex items-center space-x-2">
          <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"></div>
          <span className="text-gray-600">Loading...</span>
        </div>
      </div>
    )
  }

  // Show login if not authenticated
  if (!isAuthenticated) {
    return <AuthLogin onLogin={handleLogin} />
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <h1 className="text-2xl font-semibold text-gray-900">InstaMed Chat CMS</h1>
            {currentUser && (
              <div className="text-sm text-gray-600">
                Welcome back, <span className="font-medium">{currentUser.full_name || currentUser.email}</span>
                <Badge variant="secondary" className="ml-2">{currentUser.role}</Badge>
              </div>
            )}
          </div>
          <div className="flex items-center gap-4">
            {/* Connection Status */}
            <div className="flex items-center gap-2 text-sm">
              <div className={`w-2 h-2 rounded-full ${
                connectionStatus === 'connected' ? 'bg-green-500' :
                connectionStatus === 'testing' ? 'bg-yellow-500' :
                'bg-red-500'
              }`} />
              <span className="text-gray-600">
                {connectionStatus === 'connected' ? 'Connected to API' :
                 connectionStatus === 'testing' ? 'Testing connection...' :
                 'API Connection Failed'}
              </span>
            </div>
            {/* API URL */}
            <div className="text-xs text-gray-500">
              {API_BASE_URL}
            </div>
            {/* Admin Logout Button */}
            <Button 
              variant="outline" 
              size="sm" 
              onClick={handleLogout}
              className="flex items-center gap-2"
            >
              <LogOut className="h-4 w-4" />
              Logout
            </Button>
          </div>
        </div>
        {error && (
          <div className="mt-2 text-sm text-amber-600 bg-amber-50 px-3 py-2 rounded-md">
            {error}
          </div>
        )}
      </header>

      {/* Navigation Tabs */}
      <nav className="bg-white border-b border-gray-200">
        <div className="container mx-auto px-6">
          <div className="flex space-x-8">
            <button
              onClick={() => setActiveTab('dashboard')}
              className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                activeTab === 'dashboard'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <div className="flex items-center space-x-2">
                <MessageCircle className="h-4 w-4" />
                <span>Dashboard</span>
              </div>
            </button>
            
            {/* Show Admin Users tab only for authenticated users */}
            {currentUser && (
              <button
                onClick={() => setActiveTab('admin-users')}
                className={`py-4 px-1 border-b-2 font-medium text-sm transition-colors ${
                  activeTab === 'admin-users'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <div className="flex items-center space-x-2">
                  <UserCog className="h-4 w-4" />
                  <span>Admin Users</span>
                  {currentUser.role === 'super_admin' && (
                    <Badge variant="secondary" className="ml-1 text-xs">Manage</Badge>
                  )}
                </div>
              </button>
            )}
          </div>
        </div>
      </nav>

      <main className="container mx-auto px-6 py-8 space-y-8">
        {activeTab === 'dashboard' && (
          <>
            {/* Statistics Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Total Conversations</CardTitle>
              <MessageCircle className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{analytics.total_conversations || totalConversations}</div>
              <p className="text-xs text-muted-foreground">All conversations</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Active Chats</CardTitle>
              <Users className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{activeChats}</div>
              <p className="text-xs text-muted-foreground">Currently in progress</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Completed</CardTitle>
              <Clock className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{completedChats}</div>
              <p className="text-xs text-muted-foreground">Successfully resolved</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Pending</CardTitle>
              <TrendingUp className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{pendingChats}</div>
              <p className="text-xs text-muted-foreground">Awaiting follow-up</p>
            </CardContent>
          </Card>
        </div>

        {/* Conversation Management */}
        <Card>
          <CardHeader>
            <CardTitle>Conversation Management</CardTitle>
            <CardDescription>Search, filter, and manage chat conversations</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Search and Filter Controls */}
            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1 relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 h-4 w-4" />
                <Input
                  type="text"
                  placeholder="Search by name, email, or purpose..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="pl-9"
                />
              </div>
              <div className="flex gap-2">
                <Select value={statusFilter} onValueChange={setStatusFilter}>
                  <SelectTrigger className="w-40">
                    <SelectValue placeholder="All Status" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="All Status">All Status</SelectItem>
                    <SelectItem value="Active">Active</SelectItem>
                    <SelectItem value="Pending">Pending</SelectItem>
                    <SelectItem value="Completed">Completed</SelectItem>
                    <SelectItem value="Archived">Archived</SelectItem>
                  </SelectContent>
                </Select>

                <Select value={typeFilter} onValueChange={setTypeFilter}>
                  <SelectTrigger className="w-40">
                    <SelectValue placeholder="All Types" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="All Types">All Types</SelectItem>
                    <SelectItem value="Web">Web</SelectItem>
                    <SelectItem value="Phone">Phone</SelectItem>
                  </SelectContent>
                </Select>

                <Button 
                  variant="outline" 
                  onClick={exportToCSV}
                  className="flex items-center gap-2"
                  disabled={filteredConversations.length === 0}
                >
                  <Download className="h-4 w-4" />
                  Export
                </Button>
              </div>
            </div>

            {/* Data Table */}
            <div className="border rounded-lg">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Conversation ID</TableHead>
                    <TableHead>User Details</TableHead>
                    <TableHead>Phone</TableHead>
                    <TableHead>Purpose</TableHead>
                    <TableHead>Messages</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Date Created</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {loading ? (
                    // Loading skeleton
                    Array.from({ length: 3 }).map((_, i) => (
                      <TableRow key={i}>
                        {Array.from({ length: 7 }).map((_, j) => (
                          <TableCell key={j}>
                            <div className="animate-pulse bg-gray-200 h-4 rounded"></div>
                          </TableCell>
                        ))}
                      </TableRow>
                    ))
                  ) : filteredConversations.length === 0 ? (
                    <TableRow>
                      <TableCell colSpan={7} className="text-center py-8">
                        <div className="flex flex-col items-center space-y-2">
                          <MessageCircle className="h-8 w-8 text-gray-400" />
                          <p className="text-sm text-gray-500">No conversations found</p>
                          <p className="text-xs text-gray-400">Try adjusting your search or filters</p>
                        </div>
                      </TableCell>
                    </TableRow>
                  ) : (
                    filteredConversations.map((conversation) => (
                      <TableRow key={conversation.id} className="hover:bg-gray-50">
                        <TableCell className="font-medium">
                          #{conversation.id}
                        </TableCell>
                        <TableCell>
                          <div className="space-y-1">
                            <div className="font-medium">{conversation.user_name || 'Unknown'}</div>
                            <div className="text-sm text-gray-600">{conversation.user_email || 'No email'}</div>
                          </div>
                        </TableCell>
                        <TableCell>
                          {conversation.user_phone || 'No phone'}
                        </TableCell>
                        <TableCell>
                          <Badge variant="outline">
                            {conversation.user_purpose || 'General'}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <Badge variant="secondary">
                            {Array.isArray(conversation.msg) ? conversation.msg.length : 0} messages
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <Badge className="bg-green-100 text-green-800">
                            Active
                          </Badge>
                        </TableCell>
                        <TableCell>
                          {new Date(conversation.dt_inserted).toLocaleDateString()}
                        </TableCell>
                        <TableCell className="text-right">
                          <div className="flex items-center justify-end gap-2">
                            <Button 
                              variant="ghost" 
                              size="sm"
                              onClick={() => setSelectedConversation(conversation)}
                            >
                              <Eye className="h-4 w-4" />
                            </Button>
                            <Button variant="ghost" size="sm">
                              <MoreHorizontal className="h-4 w-4" />
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>
        </>
        )}

        {/* Admin Users Tab */}
        {activeTab === 'admin-users' && (
          <AdminUserManagement currentUser={currentUser} />
        )}
      </main>
    </div>
  )
}