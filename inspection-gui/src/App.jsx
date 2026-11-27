import { useState } from 'react'

const API = import.meta.env.VITE_API_BASE_URL

function App() {
  const [health, setHealth] = useState(null)
  const [training, setTraining] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function connectServer() {
    setLoading(true)
    setError('')
    setHealth(null)
    setTraining(null)

    try {
      const healthRes = await fetch(`${API}/health`)

      if (!healthRes.ok) {
        throw new Error(`Health API: ${healthRes.status}`)
      }

      setHealth(await healthRes.json())

      const trainingRes = await fetch(
        `${API}/tools/get_training_status`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({}),
        }
      )

      if (!trainingRes.ok) {
        throw new Error(`Training API: ${trainingRes.status}`)
      }

      setTraining(await trainingRes.json())
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main style={{ padding: '40px', textAlign: 'left' }}>
      <h1>Real-IAD 5시점 제조 외관검사</h1>
      <p>중앙 서버: {API}</p>

      <button onClick={connectServer} disabled={loading}>
        {loading ? '연결 중...' : '서버 연결 테스트'}
      </button>

      <h2>서버 상태</h2>
      <p>{health ? `연결 성공: ${health.status}` : '미확인'}</p>

      {error && (
        <p style={{ color: 'red' }}>오류: {error}</p>
      )}

      {training && (
        <>
          <h2>검사 데이터 현황</h2>

          <p>검수 확정: {training.approved_samples?.num ?? '-'}건</p>
          <p>검수 대기: {training.pending_candidates?.num ?? '-'}건</p>
          <p>퓨전 보류: {training.hold_candidates?.num ?? '-'}건</p>
          <p>융합 처리: {training.fusion_processed_products ?? '-'}건</p>

          <h2>모델 기준 데이터</h2>

          {Object.entries(training.model_baselines ?? {}).map(
            ([version, count]) => (
              <p key={version}>
                {version}: {count.toLocaleString()}건
              </p>
            )
          )}

          <h2>API 원본 응답</h2>
          <pre style={{ whiteSpace: 'pre-wrap' }}>
            {JSON.stringify(training, null, 2)}
          </pre>
        </>
      )}
    </main>
  )
}

export default App