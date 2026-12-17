using System.Collections.Generic;
using UnityEngine;

namespace CloudQuest
{
    /// <summary>
    /// On-screen help: the level number, what the picked cloud does and its
    /// science fact, a bar of the five clouds with their keys, and a hint
    /// whenever a click was refused. A learner who has to be told the
    /// controls out loud has not been given a playable level.
    ///
    /// Drawn with the immediate mode GUI so a level needs no canvas set up.
    /// </summary>
    public class LevelHud : MonoBehaviour
    {
        [SerializeField] private LevelProgress progress;
        [SerializeField] private CloudController clouds;
        [SerializeField] private LevelExit exit;

        private const float Margin = 12f;
        private const float Pad = 12f;

        private static readonly Color PanelColour = new Color(0f, 0f, 0f, 0.5f);
        private static readonly Color ChipColour = new Color(0f, 0f, 0f, 0.55f);
        private static readonly Color LockedColour = new Color(0f, 0f, 0f, 0.3f);
        private static readonly Color PickedColour = new Color(0.25f, 0.55f, 0.95f, 0.9f);
        private static readonly Color HintColour = new Color(1f, 0.88f, 0.45f, 1f);

        private GUIStyle heading;
        private GUIStyle body;
        private GUIStyle small;
        private GUIStyle controlsLine;
        private GUIStyle chipName;
        private GUIStyle chipNote;
        private GUIStyle hint;
        private GUIStyle done;

        private bool seenSelection;
        private CloudType lastSelected;
        private float pickedAt = -10f;

        private void Awake()
        {
            // Messages are static, so a hint from the previous level would
            // otherwise still be showing when this one loads.
            LevelMessages.Clear();
        }

        private void OnGUI()
        {
            MakeStyles();
            NoticeSelection();

            float barTop = DrawCloudBar();
            DrawInfo();
            DrawHint(barTop);
            DrawLevelComplete();
        }

        private void NoticeSelection()
        {
            if (clouds == null)
            {
                return;
            }

            if (!seenSelection || clouds.Selected != lastSelected)
            {
                seenSelection = true;
                lastSelected = clouds.Selected;
                pickedAt = Time.unscaledTime;
            }
        }

        /// <summary>Top left: level, what the picked cloud does, and its fact.</summary>
        private void DrawInfo()
        {
            float width = Mathf.Min(500f, Screen.width - Margin * 2f);
            float inner = width - Pad * 2f;

            string title = "Level " + (progress != null ? progress.Label : "-");
            IList<CloudType> fresh = progress != null ? progress.NewClouds : null;
            if (fresh != null && fresh.Count > 0)
            {
                title += "    New: " + NameList(fresh);
            }

            string effect = string.Empty;
            string fact = string.Empty;
            if (clouds != null)
            {
                CloudType type = clouds.Selected;
                effect = CloudScience.KeyOf(type) + "  " + CloudScience.DisplayName(type) + ": " + CloudScience.Effect(type);
                if (progress != null && !progress.RainFalls && CloudScience.RainfallRate(type) > 0f)
                {
                    effect += " (No rain in World " + progress.World + ".)";
                }

                fact = CloudScience.Fact(type);
            }

            float titleHeight = heading.CalcHeight(new GUIContent(title), inner);
            float effectHeight = effect.Length > 0 ? body.CalcHeight(new GUIContent(effect), inner) : 0f;
            float factHeight = fact.Length > 0 ? small.CalcHeight(new GUIContent(fact), inner) : 0f;
            float height = Pad + titleHeight + 4f + effectHeight + 4f + factHeight + Pad;

            Fill(new Rect(Margin, Margin, width, height), PanelColour);

            float y = Margin + Pad;
            GUI.Label(new Rect(Margin + Pad, y, inner, titleHeight), title, heading);
            y += titleHeight + 4f;
            GUI.Label(new Rect(Margin + Pad, y, inner, effectHeight), effect, body);
            y += effectHeight + 4f;
            GUI.Label(new Rect(Margin + Pad, y, inner, factHeight), fact, small);
        }

        /// <summary>Bottom: one chip per cloud, the picked one raised and lit. Returns the bar's top edge.</summary>
        private float DrawCloudBar()
        {
            const float gap = 8f;
            const float chipHeight = 50f;
            int count = CloudScience.KeyCount;
            float chipWidth = Mathf.Min(150f, (Screen.width - Margin * 2f - gap * (count - 1)) / count);
            float total = chipWidth * count + gap * (count - 1);
            float left = (Screen.width - total) * 0.5f;

            string controls = "Left-click a glowing spot: form    Left-click a cloud: change    Right-click a cloud: remove    A D: move    Space: jump";
            float controlsHeight = controlsLine.CalcHeight(new GUIContent(controls), Screen.width - Margin * 2f);
            float controlsTop = Screen.height - Margin - controlsHeight;
            float chipTop = controlsTop - 6f - chipHeight;

            for (int key = 1; key <= count; key++)
            {
                CloudType type = CloudScience.ForKey(key);
                bool unlocked = clouds == null || clouds.IsUnlocked(type);
                bool picked = clouds != null && clouds.Selected == type;

                Rect chip = new Rect(left + (key - 1) * (chipWidth + gap), chipTop, chipWidth, chipHeight);
                if (picked)
                {
                    // the picked chip hops up and settles, so a key press is acknowledged
                    float t = (Time.unscaledTime - pickedAt) / 0.3f;
                    float lift = 6f + 8f * (1f - CloudFx.OutBack(t));
                    chip.y -= lift;
                }

                Fill(chip, picked ? PickedColour : unlocked ? ChipColour : LockedColour);

                Color old = GUI.color;
                GUI.color = unlocked ? Color.white : new Color(1f, 1f, 1f, 0.45f);

                GUI.Label(new Rect(chip.x + 8f, chip.y + 4f, chip.width - 12f, 24f),
                          key + "  " + CloudScience.DisplayName(type), chipName);
                GUI.Label(new Rect(chip.x + 8f, chip.y + 27f, chip.width - 12f, 20f),
                          unlocked ? WhereItForms(type) : "Unlocks in " + CloudCurriculum.UnlocksIn(type), chipNote);

                GUI.color = old;
            }

            GUI.Label(new Rect(Margin, controlsTop, Screen.width - Margin * 2f, controlsHeight), controls, controlsLine);
            return chipTop - 14f;
        }

        private void DrawHint(float barTop)
        {
            string text = LevelMessages.Current(Time.time);
            if (string.IsNullOrEmpty(text))
            {
                return;
            }

            float width = Mathf.Min(640f, Screen.width - Margin * 2f);
            float height = hint.CalcHeight(new GUIContent(text), width - Pad * 2f) + 12f;
            Rect box = new Rect((Screen.width - width) * 0.5f, barTop - height - 6f, width, height);
            Fill(box, PanelColour);
            GUI.Label(new Rect(box.x + Pad, box.y + 6f, box.width - Pad * 2f, box.height - 12f), text, hint);
        }

        private void DrawLevelComplete()
        {
            if (exit != null && exit.Reached)
            {
                GUI.Label(new Rect(0, Screen.height * 0.35f, Screen.width, 60), "Level complete", done);
            }
        }

        private static string WhereItForms(CloudType type)
        {
            switch (type)
            {
                case CloudType.Cirrus:       return "Blue (high) spots";
                case CloudType.Cumulonimbus: return "Change a cumulus";
                default:                     return "White (low) spots";
            }
        }

        private static string NameList(IList<CloudType> types)
        {
            System.Text.StringBuilder names = new System.Text.StringBuilder();
            for (int i = 0; i < types.Count; i++)
            {
                if (i > 0)
                {
                    names.Append(", ");
                }

                names.Append(CloudScience.DisplayName(types[i]));
            }

            return names.ToString();
        }

        private static void Fill(Rect rect, Color colour)
        {
            Color old = GUI.color;
            GUI.color = colour;
            GUI.DrawTexture(rect, Texture2D.whiteTexture);
            GUI.color = old;
        }

        private void MakeStyles()
        {
            if (heading != null)
            {
                return;
            }

            heading = new GUIStyle(GUI.skin.label);
            heading.fontSize = 20;
            heading.fontStyle = FontStyle.Bold;
            heading.wordWrap = true;
            heading.normal.textColor = Color.white;

            body = new GUIStyle(GUI.skin.label);
            body.fontSize = 15;
            body.wordWrap = true;
            body.normal.textColor = Color.white;

            small = new GUIStyle(body);
            small.fontSize = 13;
            small.normal.textColor = new Color(0.88f, 0.92f, 1f);

            controlsLine = new GUIStyle(small);
            controlsLine.alignment = TextAnchor.UpperCenter;

            chipName = new GUIStyle(body);
            chipName.fontSize = 15;
            chipName.fontStyle = FontStyle.Bold;
            chipName.wordWrap = false;
            chipName.clipping = TextClipping.Clip;

            chipNote = new GUIStyle(small);
            chipNote.fontSize = 12;
            chipNote.wordWrap = false;
            chipNote.clipping = TextClipping.Clip;

            hint = new GUIStyle(body);
            hint.alignment = TextAnchor.MiddleCenter;
            hint.normal.textColor = HintColour;

            done = new GUIStyle(heading);
            done.fontSize = 34;
            done.alignment = TextAnchor.MiddleCenter;
        }
    }
}
