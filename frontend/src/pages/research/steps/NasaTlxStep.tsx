import { useState, useMemo } from 'react'
import { Gauge, ArrowRight, Scale } from 'lucide-react'
import { researchApi } from '../researchApi'
import type { InterfaceArm, TlxDimension, WorkloadPayload } from '../types'

interface Props {
  participantId: number
  arm: InterfaceArm
  dimensions: TlxDimension[]
  onDone: () => void
}

type Step = 'pairwise' | 'rating' | 'submitting'

const DIM_COLORS: Record<string, string> = {
  mental_demand: '#4F46E5',
  physical_demand: '#0891B2',
  temporal_demand: '#059669',
  performance: '#D97706',
  effort: '#DC2626',
  frustration: '#7C3AED',
}

/** Full NASA Task Load Index: 15 pairwise comparisons + six 0-100 ratings. */
export default function NasaTlxStep({ participantId, arm, dimensions, onDone }: Props) {
  const pairs = useMemo<[TlxDimension, TlxDimension][]>(() => {
    const out: [TlxDimension, TlxDimension][] = []
    for (let i = 0; i < dimensions.length; i++) {
      for (let j = i + 1; j < dimensions.length; j++) {
        out.push([dimensions[i], dimensions[j]])
      }
    }
    return out
  }, [dimensions])

  const defaultRatings = useMemo(
    () => Object.fromEntries(dimensions.map((d) => [d.key, 50])) as Record<string, number>,
    [dimensions],
  )

  const [step, setStep] = useState<Step>('pairwise')
  const [pairIndex, setPairIndex] = useState(0)
  const [selections, setSelections] = useState<string[]>([])
  const [ratings, setRatings] = useState<Record<string, number>>(defaultRatings)
  const [ratingIndex, setRatingIndex] = useState(0)

  const handlePairSelect = (key: string) => {
    const next = [...selections, key]
    setSelections(next)
    if (pairIndex + 1 < pairs.length) {
      setPairIndex(pairIndex + 1)
    } else {
      setStep('rating')
    }
  }

  const handleRatingNext = () => {
    if (ratingIndex + 1 < dimensions.length) {
      setRatingIndex(ratingIndex + 1)
    } else {
      submit()
    }
  }

  const submit = async () => {
    setStep('submitting')
    const payload: WorkloadPayload = {
      interface: arm,
      mental_demand: ratings.mental_demand,
      physical_demand: ratings.physical_demand,
      temporal_demand: ratings.temporal_demand,
      performance: ratings.performance,
      effort: ratings.effort,
      frustration: ratings.frustration,
      selections,
    }
    try {
      await researchApi.recordWorkload(participantId, payload)
      onDone()
    } catch {
      setStep('rating')
    }
  }

  if (step === 'submitting') {
    return (
      <div className="max-w-2xl mx-auto text-center py-20">
        <div className="w-10 h-10 border-4 border-teal-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-gray-500">Saving your workload assessment...</p>
      </div>
    )
  }

  if (step === 'pairwise') {
    const [dimA, dimB] = pairs[pairIndex]
    const progress = ((pairIndex + 1) / pairs.length) * 100

    return (
      <div className="max-w-xl mx-auto">
        <div className="flex items-center gap-2 mb-1">
          <Scale className="w-5 h-5 text-teal-600" />
          <h2 className="text-[22px] font-bold text-gray-900">Workload comparison</h2>
        </div>
        <p className="text-[14px] text-gray-500 mb-5">
          For the{' '}
          <span className="font-semibold text-teal-700">
            {arm === 'traditional' ? 'Traditional' : 'Relational'}
          </span>{' '}
          interface, tap the factor that contributed more to your workload.
        </p>

        <div className="mb-5">
          <div className="flex justify-between text-[12px] text-gray-400 mb-1">
            <span>Comparison {pairIndex + 1} of {pairs.length}</span>
            <span>{Math.round(progress)}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div className="bg-teal-500 h-2 rounded-full transition-all" style={{ width: `${progress}%` }} />
          </div>
        </div>

        <div className="flex flex-col gap-4">
          {[dimA, dimB].map((dim) => (
            <button
              key={dim.key}
              onClick={() => handlePairSelect(dim.key)}
              className="group w-full text-left bg-white rounded-xl border border-sage-200/70 p-5 hover:border-teal-400 hover:shadow-md transition-all"
            >
              <div className="flex items-center gap-3">
                <span
                  className="w-3 h-3 rounded-full shrink-0"
                  style={{ backgroundColor: DIM_COLORS[dim.key] || '#0d9488' }}
                />
                <div>
                  <p className="font-semibold text-gray-900 group-hover:text-teal-700 transition-colors">
                    {dim.label}
                  </p>
                  <p className="text-[13px] text-gray-500 mt-0.5 leading-relaxed">{dim.question}</p>
                </div>
              </div>
            </button>
          ))}
        </div>
      </div>
    )
  }

  const dim = dimensions[ratingIndex]
  const ratingProgress = ((ratingIndex + 1) / dimensions.length) * 100

  return (
    <div className="max-w-xl mx-auto">
      <div className="flex items-center gap-2 mb-1">
        <Gauge className="w-5 h-5 text-teal-600" />
        <h2 className="text-[22px] font-bold text-gray-900">Workload rating</h2>
      </div>
      <p className="text-[14px] text-gray-500 mb-5">
        Rate each dimension for the{' '}
        <span className="font-semibold text-teal-700">
          {arm === 'traditional' ? 'Traditional' : 'Relational'}
        </span>{' '}
        interface.
      </p>

      <div className="mb-5">
        <div className="flex justify-between text-[12px] text-gray-400 mb-1">
          <span>Dimension {ratingIndex + 1} of {dimensions.length}</span>
          <span>{Math.round(ratingProgress)}%</span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-2">
          <div className="bg-violet-500 h-2 rounded-full transition-all" style={{ width: `${ratingProgress}%` }} />
        </div>
      </div>

      <div className="bg-white rounded-xl border border-sage-200/70 p-5 mb-6">
        <div className="flex items-center gap-2 mb-3">
          <span
            className="w-3 h-3 rounded-full shrink-0"
            style={{ backgroundColor: DIM_COLORS[dim.key] || '#0d9488' }}
          />
          <h3 className="text-[18px] font-bold text-gray-900">{dim.label}</h3>
        </div>
        <p className="text-[14px] text-gray-500 mb-6 leading-relaxed">{dim.question}</p>

        <div className="space-y-4">
          <input
            type="range"
            min={0}
            max={100}
            step={5}
            value={ratings[dim.key]}
            onChange={(e) => setRatings((prev) => ({ ...prev, [dim.key]: Number(e.target.value) }))}
            className="w-full accent-violet-600 cursor-pointer"
          />
          <div className="flex justify-between text-[12px] text-gray-400">
            <span>{dim.low} (0)</span>
            <span className="font-bold text-violet-700 text-[16px]">{ratings[dim.key]}</span>
            <span>{dim.high} (100)</span>
          </div>
        </div>
      </div>

      <button
        onClick={handleRatingNext}
        className="flex items-center gap-2 px-6 py-3 rounded-xl text-[14px] font-semibold text-white bg-gradient-to-r from-violet-500 to-violet-600 hover:from-violet-400 hover:to-violet-500 transition-all shadow-soft"
      >
        {ratingIndex + 1 < dimensions.length ? 'Next dimension' : 'Submit workload'}
        <ArrowRight className="w-4 h-4" />
      </button>
    </div>
  )
}
