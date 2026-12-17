namespace CloudQuest
{
    /// <summary>
    /// The one line of text the HUD shows under the cloud bar. Clouds, signs
    /// and level pieces all post here, so a newer message always replaces an
    /// older one instead of two pieces talking over each other.
    /// Times are passed in (Time.time in the game) so this needs no engine.
    /// </summary>
    public static class LevelMessages
    {
        public const float DefaultSeconds = 4f;

        private static string text = "";
        private static float until = float.NegativeInfinity;

        public static void Say(string message, float now, float seconds = DefaultSeconds)
        {
            text = message ?? "";
            until = now + seconds;
        }

        public static string Current(float now)
        {
            return now > until ? "" : text;
        }

        public static void Clear()
        {
            text = "";
            until = float.NegativeInfinity;
        }
    }
}
