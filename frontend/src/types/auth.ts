export interface AuthUser {
  id: string
  email: string
  created_at: string
}

export interface OrganizationMembership {
  id: string
  name: string
  role: 'OWNER' | 'ADMIN' | 'MEMBER'
}

export interface CurrentUser extends AuthUser {
  organizations: OrganizationMembership[]
}

export interface AuthResponse {
  access_token: string
  token_type: 'bearer'
  user: AuthUser
}

export interface ApiMessage {
  message: string
}
