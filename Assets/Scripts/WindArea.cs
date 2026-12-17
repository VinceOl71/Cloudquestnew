using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// A stretch of open ground the wind blows across (the coastal road in
    /// Level 4-1). It draws streaks of wind blowing to the left; the storm
    /// track decides how hard the wind pushes anyone standing in it.
    /// </summary>
    public class WindArea : MonoBehaviour
    {
        [Tooltip("Size of the windy area, centred on this object.")]
        [SerializeField] private Vector2 area = new Vector2(8f, 4f);

        [Tooltip("Most wind streaks on show at once.")]
        [SerializeField] private int streaks = 18;

        [Tooltip("Speed of the streaks, in world units per second.")]
        [SerializeField] private float streakSpeed = 14f;

        private static readonly Color StreakColour = new Color(0.85f, 0.92f, 1f, 0.55f);

        private SpriteRenderer[] lines;
        private float[] lengths;

        /// <summary>How hard the wind is blowing here, 0 (still) to 1 (full). Set by the storm track.</summary>
        public float Strength { get; set; }

        public Vector2 Area { get { return area; } }

        public bool Contains(Vector2 point)
        {
            Vector2 centre = transform.position;
            return Mathf.Abs(point.x - centre.x) <= area.x * 0.5f && Mathf.Abs(point.y - centre.y) <= area.y * 0.5f;
        }

        private void Awake()
        {
            lines = new SpriteRenderer[Mathf.Max(0, streaks)];
            lengths = new float[lines.Length];
            for (int i = 0; i < lines.Length; i++)
            {
                GameObject go = new GameObject("Wind streak");
                go.transform.SetParent(transform, false);
                go.transform.rotation = Quaternion.Euler(0f, 0f, 90f);
                SpriteRenderer line = go.AddComponent<SpriteRenderer>();
                line.sprite = CloudFx.Streak;
                line.sortingOrder = 20;
                lines[i] = line;
                Respawn(i, Random.Range(-area.x * 0.5f, area.x * 0.5f));
            }
        }

        private void Update()
        {
            Vector2 centre = transform.position;
            for (int i = 0; i < lines.Length; i++)
            {
                Transform t = lines[i].transform;
                Vector3 p = t.position + Vector3.left * streakSpeed * Time.deltaTime;
                if (p.x < centre.x - area.x * 0.5f)
                {
                    Respawn(i, area.x * 0.5f);
                    continue;
                }
                t.position = p;
                Color c = StreakColour;
                c.a *= Mathf.Clamp01(Strength) * (i < lines.Length * Mathf.Clamp01(Strength + 0.2f) ? 1f : 0f);
                lines[i].color = c;
            }
        }

        private void Respawn(int i, float x)
        {
            Vector2 centre = transform.position;
            lengths[i] = Random.Range(0.6f, 1.6f);
            Transform t = lines[i].transform;
            t.position = new Vector3(centre.x + x, centre.y + Random.Range(-area.y * 0.5f, area.y * 0.5f), 0f);
            t.localScale = new Vector3(0.6f, lengths[i], 1f);
        }

        private void OnDrawGizmos()
        {
            Gizmos.color = new Color(0.7f, 0.85f, 1f, 0.6f);
            Gizmos.DrawWireCube(transform.position, area);
        }
    }
}
