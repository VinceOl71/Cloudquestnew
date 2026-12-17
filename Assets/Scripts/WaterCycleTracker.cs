using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// The water cycle checklist in the top right corner of World 3. Level
    /// pieces tick stages as they happen (the vapor rising, the cloud forming,
    /// the lake filling, the river reaching the sea); a stage only ticks once
    /// the one before it has. The level's exit waits for the checklist.
    /// </summary>
    public class WaterCycleTracker : MonoBehaviour
    {
        [Tooltip("First stage this level teaches. Stages before it start ticked (3-2 starts at Precipitation).")]
        [SerializeField] private WaterCycleStage firstStage = WaterCycleStage.Evaporation;

        [Tooltip("Last stage this level teaches. The exit opens once it is ticked.")]
        [SerializeField] private WaterCycleStage lastStage = WaterCycleStage.Condensation;

        private const float Margin = 16f;
        private const float Pad = 12f;
        private static readonly Color PanelColour = new Color(0.05f, 0.08f, 0.16f, 0.72f);
        private static readonly Color TickedColour = new Color(0.55f, 1f, 0.6f, 1f);
        private static readonly Color WaitingColour = new Color(1f, 1f, 1f, 0.75f);

        private WaterCycleChecklist checklist;
        private GUIStyle title;
        private GUIStyle line;
        private Texture2D panel;

        private WaterCycleChecklist Checklist
        {
            get
            {
                if (checklist == null)
                {
                    checklist = new WaterCycleChecklist(firstStage, lastStage);
                }
                return checklist;
            }
        }

        public bool LevelDone { get { return Checklist.LevelDone; } }

        public bool IsTicked(WaterCycleStage stage) { return Checklist.IsTicked(stage); }

        /// <summary>Ticks a stage if it is the next one, and says so. Returns false otherwise.</summary>
        public bool Tick(WaterCycleStage stage)
        {
            if (!Checklist.Tick(stage))
            {
                return false;
            }
            LevelMessages.Say("\u2713 " + WaterCycleChecklist.Label(stage), Time.time);
            return true;
        }

        private void OnGUI()
        {
            if (title == null)
            {
                title = new GUIStyle(GUI.skin.label);
                title.fontSize = 17;
                title.fontStyle = FontStyle.Bold;
                title.normal.textColor = Color.white;
                line = new GUIStyle(GUI.skin.label);
                line.fontSize = 15;
                panel = new Texture2D(1, 1);
                panel.SetPixel(0, 0, Color.white);
                panel.Apply();
            }

            const int stages = 4;
            const float lineHeight = 22f;
            float width = 220f;
            float height = Pad * 2f + 26f + lineHeight * stages;
            Rect box = new Rect(Screen.width - Margin - width, Margin, width, height);

            Color old = GUI.color;
            GUI.color = PanelColour;
            GUI.DrawTexture(box, panel);
            GUI.color = old;

            float y = box.y + Pad;
            GUI.Label(new Rect(box.x + Pad, y, width - Pad * 2f, 24f), "Water cycle", title);
            y += 26f;
            for (int i = 0; i < stages; i++)
            {
                WaterCycleStage stage = (WaterCycleStage)i;
                bool ticked = Checklist.IsTicked(stage);
                line.normal.textColor = ticked ? TickedColour : WaitingColour;
                string mark = ticked ? "[\u2713] " : "[  ] ";
                GUI.Label(new Rect(box.x + Pad, y, width - Pad * 2f, lineHeight), mark + WaterCycleChecklist.Label(stage), line);
                y += lineHeight;
            }
        }
    }
}
