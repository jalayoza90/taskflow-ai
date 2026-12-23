import { createSlice, type PayloadAction } from '@reduxjs/toolkit'

interface AuthState {
  accessToken: string | null
  initialized: boolean
}

const initialState: AuthState = { accessToken: null, initialized: false }

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    sessionStarted(state, action: PayloadAction<string>) {
      state.accessToken = action.payload
      state.initialized = true
    },
    sessionEnded(state) {
      state.accessToken = null
      state.initialized = true
    },
  },
})

export const { sessionStarted, sessionEnded } = authSlice.actions
export default authSlice.reducer
