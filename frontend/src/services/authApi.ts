import type { ApiMessage, AuthResponse, CurrentUser } from '../types/auth'
import { apiRequest } from './apiClient'

export const authApi = {
  register: (input: { email: string; password: string; organization_name: string }) =>
    apiRequest<AuthResponse>('/auth/register', { method: 'POST', body: input, authenticated: false }),
  login: (input: { email: string; password: string }) =>
    apiRequest<AuthResponse>('/auth/login', { method: 'POST', body: input, authenticated: false }),
  refresh: () => apiRequest<AuthResponse>('/auth/refresh', { method: 'POST', body: {}, authenticated: false }),
  logout: () => apiRequest<void>('/auth/logout', { method: 'POST', body: {}, authenticated: false }),
  me: () => apiRequest<CurrentUser>('/auth/me'),
  forgotPassword: (email: string) =>
    apiRequest<ApiMessage>('/auth/password/forgot', { method: 'POST', body: { email }, authenticated: false }),
  resetPassword: (token: string, newPassword: string) =>
    apiRequest<ApiMessage>('/auth/password/reset', {
      method: 'POST',
      body: { token, new_password: newPassword },
      authenticated: false,
    }),
  changePassword: (currentPassword: string, newPassword: string) =>
    apiRequest<ApiMessage>('/auth/password/change', {
      method: 'POST',
      body: { current_password: currentPassword, new_password: newPassword },
    }),
}
