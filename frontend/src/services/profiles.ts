import { bindProfile, request, USE_MOCK } from './request'

export interface Profile {
  id: string
  name: string
  active?: number
}

export let currentProfile: Profile = { id: 'default', name: '默认档案' }

export function getProfiles() {
  return request<Profile[]>({ method: 'get', url: '/profiles' })
}

export async function initializeProfile() {
  if (USE_MOCK) return
  const profiles = await getProfiles()
  currentProfile = profiles.find(p => p.active) ?? profiles[0]
  bindProfile(currentProfile.id)
}

export async function activateProfile(id: string, newName: string) {
  if (!id) {
    const created = await request<Profile>({ method: 'post', url: '/profiles', data: { name: newName } })
    id = created.id
  }
  await request({ method: 'post', url: `/profiles/${id}/activate` })
  // Drop previews, pending feedback and the previous profile's in-memory history.
  window.history.replaceState(null, '', '#/')
  window.location.reload()
}
