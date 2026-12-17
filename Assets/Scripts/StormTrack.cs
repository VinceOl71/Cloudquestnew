using System.Collections.Generic;
using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// Runs the weather in World 4. The level is split into stretches, one
    /// per storm stage; as the player walks right the stage moves on, the sky
    /// darkens, rain sets in and the wind pushes back. A weather box in the
    /// top right shows the stage and its warning signal.
    /// </summary>
    public class StormTrack : MonoBehaviour
    {
        [Tooltip("The player the wind pushes.")]
        [SerializeField] private PlayerMovement player;

        [Tooltip("World x where each stage starts, left to right. Same length as Stages.")]
        [SerializeField] private float[] stageStartX = new float[] { 0f };

        [Tooltip("The stage for each stretch, in the same order as Stage Start X.")]
        [SerializeField] private StormStage[] stages = new StormStage[] { StormStage.LowPressureArea };

        [Tooltip("Sky and background art that darkens as the storm grows.")]
        [SerializeField] private SpriteRenderer[] sky = new SpriteRenderer[0];

        [Tooltip("Open ground where the typhoon's wind reaches the player (the coastal road).")]
        [SerializeField] private WindArea[] exposed = new WindArea[0];

        [Tooltip("Camera the rain falls around. Falls back to the main camera.")]
        [SerializeField] private Camera view;

        [Tooltip("Most raindrops on screen at full rain.")]
        [SerializeField] private int maxDrops = 90;

        private static readonly Color StormSky = new Color(0.25f, 0.28f, 0.35f, 1f);
        private static readonly Color RainColour = new Color(0.75f, 0.82f, 0.95f, 0.6f);

        private const float Margin = 16f;
        private const float Pad = 12f;
        private static readonly Color PanelColour = new Color(0.05f, 0.08f, 0.16f, 0.72f);

        private Color[] skyColours;
        private float darkness;
        private float rain;
        private float wind;
        private float stageChangedAt = -10f;
        private bool seenStage;

        private readonly List<SpriteRenderer> drops = new List<SpriteRenderer>();
        private Transform dropParent;

        private GUIStyle title;
        private GUIStyle stageStyle;
        private GUIStyle signalStyle;
        private Texture2D panel;

        public StormStage Current { get; private set; }

        private void Awake()
        {
            skyColours = new Color[sky.Length];
            for (int i = 0; i < sky.Length; i++)
            {
                skyColours[i] = sky[i] != null ? sky[i].color : Color.white;
            }
            dropParent = new GameObject("Storm rain").transform;
            dropParent.SetParent(transform, false);
            Current = StageAt(player != null ? player.transform.position.x : float.NegativeInfinity);
            darkness = StormScience.Darkness(Current);
            rain = StormScience.RainShare(Current);
        }

        /// <summary>The stage for a world x: the last stretch that starts at or before it.</summary>
        public StormStage StageAt(float x)
        {
            if (stages == null || stages.Length == 0)
            {
                return StormStage.LowPressureArea;
            }

            StormStage stage = stages[0];
            int count = Mathf.Min(stages.Length, stageStartX != null ? stageStartX.Length : 0);
            for (int i = 0; i < count; i++)
            {
                if (stageStartX[i] <= x)
                {
                    stage = stages[i];
                }
            }
            return stage;
        }

        private void FixedUpdate()
        {
            if (player == null)
            {
                return;
            }

            Vector2 at = player.transform.position;
            StormStage stage = StageAt(at.x);
            if (!seenStage || stage != Current)
            {
                seenStage = true;
                if (stage != Current)
                {
                    stageChangedAt = Time.time;
                }
                Current = stage;
            }

            bool inTheOpen = false;
            for (int i = 0; i < exposed.Length; i++)
            {
                if (exposed[i] != null && exposed[i].Contains(at))
                {
                    inTheOpen = true;
                }
            }

            float target = -StormScience.WindPush(stage, inTheOpen);
            wind = Mathf.MoveTowards(wind, target, 12f * Time.fixedDeltaTime);
            player.Wind = wind;

            float full = StormScience.WindPush(StormStage.Typhoon, true);
            for (int i = 0; i < exposed.Length; i++)
            {
                if (exposed[i] != null)
                {
                    exposed[i].Strength = StormScience.WindPush(stage, true) / full;
                }
            }
        }

        private void Update()
        {
            darkness = Mathf.MoveTowards(darkness, StormScience.Darkness(Current), Time.deltaTime * 0.5f);
            rain = Mathf.MoveTowards(rain, StormScience.RainShare(Current), Time.deltaTime * 0.6f);

            for (int i = 0; i < sky.Length; i++)
            {
                if (sky[i] != null)
                {
                    Color c = Color.Lerp(skyColours[i], StormSky, darkness);
                    c.a = skyColours[i].a;
                    sky[i].color = c;
                }
            }

            Rain();
        }

        /// <summary>Slanting rain around the camera, as much as the stage calls for.</summary>
        private void Rain()
        {
            Camera cam = view != null ? view : Camera.main;
            if (cam == null)
            {
                return;
            }

            float halfHeight = cam.orthographicSize;
            float halfWidth = halfHeight * cam.aspect;
            Vector3 centre = cam.transform.position;
            int wanted = Mathf.RoundToInt(maxDrops * rain);

            while (drops.Count < wanted)
            {
                SpriteRenderer drop = NewDrop();
                Place(drop, centre, halfWidth, halfHeight, true);
                drops.Add(drop);
            }

            Vector3 fall = new Vector3(-4f - 6f * rain, -16f, 0f) * Time.deltaTime;
            for (int i = 0; i < drops.Count; i++)
            {
                SpriteRenderer drop = drops[i];
                bool shown = i < wanted;
                drop.enabled = shown;
                if (!shown)
                {
                    continue;
                }

                Vector3 p = drop.transform.position + fall;
                if (p.y < centre.y - halfHeight - 1f || p.x < centre.x - halfWidth - 2f || p.x > centre.x + halfWidth + 2f)
                {
                    Place(drop, centre, halfWidth, halfHeight, false);
                }
                else
                {
                    drop.transform.position = p;
                }
            }
        }

        private SpriteRenderer NewDrop()
        {
            GameObject go = new GameObject("Drop");
            go.transform.SetParent(dropParent, true);
            go.transform.rotation = Quaternion.Euler(0f, 0f, -18f);
            go.transform.localScale = new Vector3(0.5f, 0.7f, 1f);
            SpriteRenderer drop = go.AddComponent<SpriteRenderer>();
            drop.sprite = CloudFx.Streak;
            drop.color = RainColour;
            drop.sortingOrder = 30;
            return drop;
        }

        private static void Place(SpriteRenderer drop, Vector3 centre, float halfWidth, float halfHeight, bool anywhere)
        {
            float y = anywhere ? Random.Range(-halfHeight, halfHeight + 1f) : halfHeight + Random.Range(0.2f, 1.5f);
            drop.transform.position = new Vector3(centre.x + Random.Range(-halfWidth, halfWidth + 3f), centre.y + y, 0f);
        }

        private void OnGUI()
        {
            if (title == null)
            {
                title = new GUIStyle(GUI.skin.label);
                title.fontSize = 15;
                title.normal.textColor = new Color(0.88f, 0.92f, 1f);
                stageStyle = new GUIStyle(GUI.skin.label);
                stageStyle.fontSize = 19;
                stageStyle.fontStyle = FontStyle.Bold;
                stageStyle.normal.textColor = Color.white;
                signalStyle = new GUIStyle(GUI.skin.label);
                signalStyle.fontSize = 16;
                signalStyle.fontStyle = FontStyle.Bold;
                panel = new Texture2D(1, 1);
                panel.SetPixel(0, 0, Color.white);
                panel.Apply();
            }

            float width = 240f;
            float height = Pad * 2f + 22f + 28f + 24f;
            Rect box = new Rect(Screen.width - Margin - width, Margin, width, height);

            // a brief flash when the stage changes, so the learner notices
            float flash = Mathf.Clamp01(1f - (Time.time - stageChangedAt) / 1.2f);
            Color old = GUI.color;
            GUI.color = Color.Lerp(PanelColour, new Color(0.9f, 0.6f, 0.1f, 0.85f), flash * 0.6f);
            GUI.DrawTexture(box, panel);
            GUI.color = old;

            float y = box.y + Pad;
            GUI.Label(new Rect(box.x + Pad, y, width - Pad * 2f, 22f), "Weather", title);
            y += 22f;
            GUI.Label(new Rect(box.x + Pad, y, width - Pad * 2f, 28f), StormScience.Name(Current), stageStyle);
            y += 28f;
            signalStyle.normal.textColor = SignalColour(Current);
            GUI.Label(new Rect(box.x + Pad, y, width - Pad * 2f, 24f), StormScience.Signal(Current), signalStyle);
        }

        private static Color SignalColour(StormStage stage)
        {
            switch (stage)
            {
                case StormStage.TropicalDepression: return new Color(1f, 0.92f, 0.4f);
                case StormStage.TropicalStorm: return new Color(1f, 0.7f, 0.3f);
                case StormStage.Typhoon: return new Color(1f, 0.45f, 0.4f);
                case StormStage.AfterTheStorm: return new Color(0.55f, 1f, 0.6f);
                default: return new Color(0.88f, 0.92f, 1f);
            }
        }

        private void OnDrawGizmos()
        {
            Gizmos.color = new Color(1f, 0.6f, 0.2f, 0.7f);
            if (stageStartX == null)
            {
                return;
            }
            for (int i = 0; i < stageStartX.Length; i++)
            {
                Vector3 x = new Vector3(stageStartX[i], transform.position.y, 0f);
                Gizmos.DrawLine(x + Vector3.down * 10f, x + Vector3.up * 10f);
            }
        }
    }
}
