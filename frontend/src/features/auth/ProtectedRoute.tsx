import { useSelector } from 'react-redux'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import type { RootState } from '../../app/store'

export function ProtectedRoute() {
  const accessToken = useSelector((state: RootState) => state.auth.accessToken)
  const location = useLocation()
  return accessToken ? <Outlet /> : <Navigate to="/login" replace state={{ from: location }} />
}
