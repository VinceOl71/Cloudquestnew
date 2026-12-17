using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// Watches a lake that rain is filling (Level 3-2). The first rain on it
    /// ticks Precipitation; once it is full it spills over into a river that
    /// runs back to the ocean, which ticks Collection.
    /// </summary>
    public class LakeOutflow : MonoBehaviour
    {
        [Tooltip("The lake the rain fills.")]
        [SerializeField] private WaterBody lake;

        [Tooltip("The checklist to tick Precipitation and Collection on.")]
        [SerializeField] private WaterCycleTracker tracker;

        [Tooltip("How far the lake has to rise before Precipitation ticks, in world units.")]
        [SerializeField] private float precipitationRise = 0.3f;

        [Tooltip("The river that runs from the full lake to the ocean. A tiled sprite; it starts with no width.")]
        [SerializeField] private SpriteRenderer river;

        [Tooltip("Seconds the river takes to reach the ocean.")]
        [SerializeField] private float flowSeconds = 2f;

        [Tooltip("Said when the lake spills over. Leave empty to say nothing.")]
        [TextArea]
        [SerializeField] private string spillMessage = "";

        private float fullWidth;
        private Vector3 riverCentre;
        private float towardOcean = 1f;
        private float spilledAt = -1f;
        private bool collected;

        private void Awake()
        {
            if (river != null)
            {
                fullWidth = river.size.x;
                riverCentre = river.transform.position;
                if (lake != null)
                {
                    towardOcean = Mathf.Sign(riverCentre.x - lake.transform.position.x);
                    if (towardOcean == 0f)
                    {
                        towardOcean = 1f;
                    }
                }
                SetRiver(0f);
            }
        }

        private void Update()
        {
            if (lake == null)
            {
                return;
            }

            if (tracker != null && !tracker.IsTicked(WaterCycleStage.Precipitation) && lake.Rise >= precipitationRise)
            {
                tracker.Tick(WaterCycleStage.Precipitation);
            }

            if (spilledAt < 0f)
            {
                if (lake.IsFull)
                {
                    spilledAt = Time.time;
                    if (river != null)
                    {
                        river.enabled = true;
                    }
                    if (!string.IsNullOrEmpty(spillMessage))
                    {
                        LevelMessages.Say(spillMessage, Time.time);
                    }
                }
                return;
            }

            float t = flowSeconds <= 0f ? 1f : Mathf.Clamp01((Time.time - spilledAt) / flowSeconds);
            if (river != null)
            {
                SetRiver(CloudFx.OutCubic(t));
            }

            if (t >= 1f && !collected)
            {
                collected = true;
                if (tracker != null)
                {
                    tracker.Tick(WaterCycleStage.Collection);
                }
            }
        }

        /// <summary>Shows a share of the river, starting from the end at the lake.</summary>
        private void SetRiver(float share)
        {
            float width = fullWidth * share;
            river.enabled = share > 0f;
            river.size = new Vector2(width, river.size.y);
            float lakeEnd = riverCentre.x - towardOcean * fullWidth * 0.5f * river.transform.lossyScale.x;
            river.transform.position = new Vector3(lakeEnd + towardOcean * width * 0.5f * river.transform.lossyScale.x,
                                                   riverCentre.y, riverCentre.z);
        }
    }
}
