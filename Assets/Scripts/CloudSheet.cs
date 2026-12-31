namespace CloudQuest
{
    /// <summary>
    /// How long to draw a cloud picture made of two ends and a middle that
    /// repeats, such as the stratus. Only whole middles fit without a cut, so
    /// the picture is drawn at the nearest length that holds a whole number of
    /// them and then stretched by the little that is left.
    /// </summary>
    public static class CloudSheet
    {
        /// <summary>The length to draw, in the same units as the arguments.</summary>
        public static float Length(float wanted, float ends, float middle)
        {
            if (middle <= 0f)
            {
                return wanted;
            }

            int middles = (int)((wanted - ends) / middle + 0.5f);
            return ends + middle * (middles < 1 ? 1 : middles);
        }
    }
}
