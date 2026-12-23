import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useDispatch } from 'react-redux'
import type { AppDispatch } from '../../app/store'
import { ApiError, setAccessToken } from '../../services/apiClient'
import { authApi } from '../../services/authApi'
import { sessionEnded } from './authSlice'
import { useAccessToken } from './authHooks'

export function useCurrentUser() {
  const accessToken = useAccessToken()
  const dispatch = useDispatch<AppDispatch>()
  const query = useQuery({
    queryKey: ['current-user'],
    queryFn: authApi.me,
    enabled: Boolean(accessToken),
    staleTime: 60_000,
  })

  useEffect(() => {
    if (query.error instanceof ApiError && query.error.status === 401) {
      setAccessToken(null)
      dispatch(sessionEnded())
    }
  }, [dispatch, query.error])

  return query
}
