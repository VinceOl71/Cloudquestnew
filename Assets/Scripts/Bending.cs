using System;
using System.Collections.Generic;

namespace CloudQuest
{
    /// <summary>How the mist moves for one use of a cloud ability.</summary>
    public enum BendingMove
    {
        Roll,    // cumulus: puffs roll inward into a ball
        Sweep,   // stratus: a flat ribbon sweeps across the spot
        Rise,    // cirrus: thin streaks shoot upward
        Pull,    // nimbus: dark mist and droplets are pulled together
        Spiral,  // cumulonimbus: a spiral climbs with the tower
        Settle,  // a cumulonimbus wound back down
        Release  // a removed cloud pulled apart
    }

    /// <summary>What the warrior does with his arms.</summary>
    public enum BendingPose { None, Raise, Thrust }

    /// <summary>Which piece of the effect a mark belongs to.</summary>
    public enum BendPart
    {
        Stance,  // mist winding up around the warrior
        Stream,  // ribbons flying from his hand to the spot
        Cloud    // what the mist does at the spot
    }

    public enum BendTone
    {
        Mist,    // white
        Air,     // pale blue glow around a ribbon
        Rain,    // dark, for rain and storm clouds
        Water    // blue droplets
    }

    /// <summary>One soft blob of mist to draw. Angle is the direction of Length, in degrees.</summary>
    public struct BendMark
    {
        public BendPart Part;
        public BendTone Tone;
        public float X, Y;
        public float Length, Width;
        public float Angle;
        public float Alpha;
        public bool Behind;   // behind the warrior, or behind the cloud
    }

    /// <summary>Where things are this frame, in world units.</summary>
    public struct BendFrame
    {
        public readonly float HandX, HandY;   // the hand that throws
        public readonly float BodyX, FeetY;   // the warrior's middle and feet
        public readonly float SpotX, SpotY;   // middle of the cloud's shape
        public readonly float Width, Height;  // size of the cloud's shape

        public BendFrame(float handX, float handY, float bodyX, float feetY,
                         float spotX, float spotY, float width, float height)
        {
            HandX = handX;
            HandY = handY;
            BodyX = bodyX;
            FeetY = feetY;
            SpotX = spotX;
            SpotY = spotY;
            Width = width;
            Height = height;
        }
    }

    /// <summary>
    /// The choreography for bending clouds: which move each cloud has, what the
    /// warrior does, and where every blob of mist is at any moment. Plain
    /// arithmetic with no engine calls, so it can be unit tested and previewed
    /// without opening Unity. CloudBender draws it.
    /// </summary>
    public static class Bending
    {
        /// <summary>Seconds after the click that the mist leaves his hand.</summary>
        public const float Throws = 0.10f;

        /// <summary>Seconds after the click that the mist reaches the spot.</summary>
        public const float Arrives = 0.24f;

        /// <summary>
        /// Seconds a new cloud's picture waits for the mist. Only the picture:
        /// the cloud can be stood on, and is finished, exactly when it always was.
        /// </summary>
        public const float CloudWaits = 0.22f;

        /// <summary>The most marks one move draws at once.</summary>
        public const int MostMarks = 96;

        // How long Cloud takes to grow a tower and to settle one, in seconds
        private const float Climb = 1.6f;
        private const float WindDown = 0.96f;

        // How long he keeps lifting while a tower climbs
        private const float LiftHeld = 1.2f;

        // When mist in the air around a spot starts moving in, just after the throw
        private const float Gathers = 0.12f;

        private const float Tau = (float)(Math.PI * 2.0);

        // ------------------------------------------------------------------
        // Which move, how long, what pose
        // ------------------------------------------------------------------

        /// <summary>The move that makes a type of cloud.</summary>
        public static BendingMove MoveFor(CloudType type)
        {
            switch (type)
            {
                case CloudType.Stratus:      return BendingMove.Sweep;
                case CloudType.Cirrus:       return BendingMove.Rise;
                case CloudType.Nimbus:       return BendingMove.Pull;
                case CloudType.Cumulonimbus: return BendingMove.Spiral;
                default:                     return BendingMove.Roll;
            }
        }

        /// <summary>The move that turns one cloud into another. A storm has to be wound down first.</summary>
        public static BendingMove MoveForChange(CloudType from, CloudType to)
        {
            return from == CloudType.Cumulonimbus ? BendingMove.Settle : MoveFor(to);
        }

        /// <summary>Seconds from the click until nothing of the move is left on screen.</summary>
        public static float Seconds(BendingMove move)
        {
            switch (move)
            {
                case BendingMove.Sweep:   return 0.72f;
                case BendingMove.Spiral:  return 1.8f;
                case BendingMove.Settle:  return 1.1f;
                case BendingMove.Release: return 0.55f;
                default:                  return 0.62f;
            }
        }

        public static BendingPose PoseAt(BendingMove move, float t)
        {
            switch (move)
            {
                case BendingMove.Rise:
                    return t < 0.45f ? BendingPose.Raise : BendingPose.None;
                case BendingMove.Spiral:
                    // scoops it up, then holds it up while the tower climbs
                    return t < 0.09f ? BendingPose.Thrust : t < LiftHeld ? BendingPose.Raise : BendingPose.None;
                case BendingMove.Release:
                    return t < 0.14f ? BendingPose.Thrust : t < 0.45f ? BendingPose.Raise : BendingPose.None;
                default:
                    return t < 0.09f ? BendingPose.Raise : t < 0.45f ? BendingPose.Thrust : BendingPose.None;
            }
        }

        // ------------------------------------------------------------------
        // Where the mist is
        // ------------------------------------------------------------------

        /// <summary>Adds every mark of a move, <paramref name="t"/> seconds after the click.</summary>
        public static void Marks(BendingMove move, float t, BendFrame at, List<BendMark> into)
        {
            if (t < 0f || t >= Seconds(move))
            {
                return;
            }

            if (move != BendingMove.Release)
            {
                Stance(move, t, at, into);
            }

            if (move != BendingMove.Release && move != BendingMove.Settle)
            {
                Stream(move, t, at, into);
            }

            float s = t - Arrives;
            float left = Seconds(move) - t;
            switch (move)
            {
                case BendingMove.Roll:    Roll(t - Gathers, left, at, into); break;
                case BendingMove.Sweep:   Sweep(s, left, at, into); break;
                case BendingMove.Rise:    Rise(s, left, at, into); break;
                case BendingMove.Pull:    Pull(t - Gathers, left, at, into); break;
                case BendingMove.Spiral:
                    Coil(EaseInOut(t / Climb), t, Clamp01(s / 0.15f) * Clamp01(left / 0.3f), at, into);
                    break;
                case BendingMove.Settle:
                    Coil(1f - EaseInOut(t / WindDown), -t, Clamp01(t / 0.1f) * Clamp01(left / 0.25f), at, into);
                    break;
                case BendingMove.Release: Release(t, left, at, into); break;
            }
        }

        /// <summary>Mist winding up around the warrior, from his feet to his hand.</summary>
        private static void Stance(BendingMove move, float t, BendFrame at, List<BendMark> into)
        {
            const int count = 22;
            const float lag = 0.01f;
            const float rise = 0.18f;

            // while he holds a tower up, the mist keeps winding
            const float again = 0.34f;
            float clock = t;
            if (move == BendingMove.Spiral && t < LiftHeld - 0.1f)
            {
                clock = t - again * (float)Math.Floor(t / again);
            }

            float tall = Math.Max(0.6f, at.HandY - at.FeetY);
            for (int k = 0; k < count; k++)
            {
                float q = (clock - k * lag) / rise;
                if (q <= 0f || q > 1f)
                {
                    continue;
                }

                float turn = q * 1.7f * Tau;
                float reach = 0.72f * (1f - 0.3f * q);
                float tail = 1f - k / (float)count;

                BendMark m = new BendMark();
                m.Part = BendPart.Stance;
                m.Tone = k % 3 == 2 ? BendTone.Air : BendTone.Mist;
                m.X = at.BodyX + reach * Cos(turn);
                m.Y = at.FeetY + 0.12f + q * (tall - 0.12f) + 0.1f * Sin(turn);
                m.Behind = Sin(turn) > 0f;
                m.Width = 0.18f + 0.14f * tail;
                m.Length = m.Width + 0.5f * Math.Abs(Sin(turn));
                m.Angle = -10f * Sin(turn);
                m.Alpha = (0.4f + 0.6f * tail) * Clamp01(q / 0.08f) * (1f - 0.35f * q)
                          * Clamp01((Seconds(move) - t) / 0.2f);
                into.Add(m);
            }
        }

        /// <summary>Two ribbons twisting around each other, inside a pale glow, from hand to spot.</summary>
        private static void Stream(BendingMove move, float t, BendFrame at, List<BendMark> into)
        {
            const int count = 15;
            const float lag = 0.0085f;
            float travel = Arrives - Throws;

            float dx = at.SpotX - at.HandX, dy = at.SpotY - at.HandY;
            float distance = (float)Math.Sqrt(dx * dx + dy * dy);
            float stretch = distance * lag / travel;
            bool dark = move == BendingMove.Pull || move == BendingMove.Spiral;

            for (int strand = 0; strand < 3; strand++)
            {
                bool glow = strand == 0;
                for (int k = 0; k < count; k++)
                {
                    if (glow && k % 2 == 1)
                    {
                        continue;
                    }

                    float u = (t - Throws - k * lag) / travel;
                    if (u <= 0f || u > 1.0001f)
                    {
                        continue;
                    }

                    float x, y, x2, y2;
                    float twist = glow ? 0f : 0.2f;
                    float phase = strand == 1 ? 0f : Tau * 0.5f;
                    Along(at, dx, dy, distance, u, twist, phase, out x, out y);
                    Along(at, dx, dy, distance, Math.Max(0f, u - 0.02f), twist, phase, out x2, out y2);

                    float tail = 1f - k / (float)count;
                    BendMark m = new BendMark();
                    m.Part = BendPart.Stream;
                    m.Tone = glow ? BendTone.Air : dark && strand == 2 ? BendTone.Rain : BendTone.Mist;
                    m.X = x;
                    m.Y = y;
                    m.Width = (glow ? 0.62f : 0.3f) * (0.45f + 0.55f * tail);
                    m.Length = Math.Max(m.Width, stretch * (glow ? 4f : 2.6f));
                    m.Angle = Degrees(y - y2, x - x2);
                    m.Alpha = (glow ? 0.5f : 0.95f) * (0.3f + 0.7f * tail) * Clamp01(u / 0.05f);
                    into.Add(m);
                }
            }
        }

        /// <summary>A point on the stream: a gentle upward arc, with a twist that is zero at both ends.</summary>
        private static void Along(BendFrame at, float dx, float dy, float distance, float u,
                                  float twist, float phase, out float x, out float y)
        {
            float length = Math.Max(0.001f, distance);
            float nx = -dy / length, ny = dx / length;
            float side = twist * Sin(u * Tau * 1.5f + phase) * Sin(u * Tau * 0.5f);
            float arc = 4f * u * (1f - u) * Math.Min(0.9f, distance * 0.14f);

            x = at.HandX + dx * u + nx * side;
            y = at.HandY + dy * u + ny * side + arc;
        }

        private static void Roll(float s, float left, BendFrame at, List<BendMark> into)
        {
            const int count = 20;
            if (s < 0f)
            {
                return;
            }

            float p = EaseInOut(s / 0.3f);
            for (int k = 0; k < count; k++)
            {
                float turn = (k + 0.5f * Noise(k)) / count * Tau - p * 4.5f;
                float reach = Lerp(0.72f + 0.2f * Noise(k + 40), 0.16f + 0.14f * Noise(k + 40), p);

                BendMark m = At(at.SpotX + Cos(turn) * reach * at.Width, at.SpotY + Sin(turn) * reach * at.Height);
                m.Tone = k % 4 == 3 ? BendTone.Air : BendTone.Mist;
                m.Width = Lerp(0.34f, 0.6f, p);
                m.Length = m.Width * Lerp(2.1f, 1.1f, p);
                m.Angle = turn / Tau * 360f + 90f;
                m.Behind = k % 3 == 0;
                m.Alpha = 0.85f * Clamp01(s / 0.05f) * Clamp01(left / 0.22f);
                into.Add(m);
            }
        }

        private static void Sweep(float s, float left, BendFrame at, List<BendMark> into)
        {
            const int perSide = 15;
            for (int k = 0; k < perSide * 2; k++)
            {
                int side = k % 2 == 0 ? 1 : -1;
                int step = k / 2;
                float p = (s - step * 0.012f) / 0.26f;
                if (p <= 0f)
                {
                    continue;
                }

                // the first blobs run to the ends; the rest stop along the way, so a flat layer is left
                float u = EaseOut(p) * (1f - step / (float)perSide * 0.95f);
                BendMark m = At(at.SpotX + side * u * at.Width * 0.5f,
                                at.SpotY + at.Height * 0.14f * Sin(u * 9f - s * 14f + (side > 0 ? 0f : 2f)));
                m.Tone = step % 4 == 3 ? BendTone.Air : BendTone.Mist;
                m.Width = Math.Max(0.16f, at.Height * 0.42f);
                m.Length = Math.Max(m.Width * 2.4f, at.Width * 0.16f);
                m.Angle = side * 8f * Cos(u * 9f - s * 14f);
                m.Alpha = 0.8f * Clamp01(p / 0.15f) * Clamp01(left / 0.24f);
                into.Add(m);
            }
        }

        private static void Rise(float s, float left, BendFrame at, List<BendMark> into)
        {
            const int count = 16;
            for (int k = 0; k < count; k++)
            {
                float p = (s - 0.045f * Noise(k)) / 0.3f;
                if (p <= 0f || p > 1f)
                {
                    continue;
                }

                // up fast, then bent over by the wind into the flat wisps of a cirrus
                float lane = (k + 0.5f) / count - 0.5f;
                float up = EaseOut(p);
                float climb = 1.7f + 0.6f * Noise(k + 20);
                float drift = 0.5f + 0.5f * Noise(k + 33);
                float top = at.SpotY + (Noise(k + 7) - 0.4f) * at.Height * 0.9f;

                BendMark m = At(at.SpotX + lane * at.Width * 0.8f - drift * 0.5f + drift * p * p,
                                top - climb * (1f - up));
                m.Tone = k % 4 == 1 ? BendTone.Air : BendTone.Mist;
                m.Width = 0.13f;
                m.Length = 1.15f;
                m.Angle = Degrees(climb * 3f * (1f - p) * (1f - p), drift * 2f * p + 0.15f);
                m.Behind = k % 3 == 0;
                m.Alpha = 0.9f * Clamp01(p / 0.12f) * Clamp01((1f - p) / 0.4f) * Clamp01(left / 0.1f);
                into.Add(m);
            }
        }

        private static void Pull(float s, float left, BendFrame at, List<BendMark> into)
        {
            const int mist = 18, drops = 14;
            if (s < 0f)
            {
                return;
            }

            for (int k = 0; k < mist + drops; k++)
            {
                bool drop = k >= mist;
                float p = EaseInOut(s / (drop ? 0.24f : 0.3f));
                float turn = (k * 0.618f % 1f) * Tau + p * 1.3f;
                float reach = Lerp(0.8f + 0.35f * Noise(k), 0.12f + 0.2f * Noise(k + 9), p);

                BendMark m = At(at.SpotX + Cos(turn) * reach * at.Width, at.SpotY + Sin(turn) * reach * at.Height);
                m.Tone = drop ? BendTone.Water : BendTone.Rain;
                m.Width = drop ? 0.13f : Lerp(0.4f, 0.75f, p);
                m.Length = drop ? 0.4f : m.Width * 1.6f;
                m.Angle = Degrees(at.SpotY - m.Y, at.SpotX - m.X);
                m.Behind = !drop && k % 2 == 0;
                m.Alpha = (drop ? 0.95f * (1f - 0.9f * p) : 0.7f) * Clamp01(s / 0.05f) * Clamp01(left / 0.2f);
                into.Add(m);
            }
        }

        /// <summary>
        /// A coil around the storm tower. It reaches from the tower's foot to
        /// however high the tower stands: 0 is a cumulus, 1 the full height.
        /// </summary>
        private static void Coil(float grown, float spin, float strength, BendFrame at, List<BendMark> into)
        {
            const int count = 36;
            const float turns = 2f;
            if (strength <= 0f)
            {
                return;
            }

            float foot = at.SpotY - at.Height * 0.5f;
            float tall = at.Height * Lerp(0.4f, 1f, Clamp01(grown));
            for (int k = 0; k < count; k++)
            {
                float f = k / (count - 1f);
                float turn = (f * turns - spin * 1.4f) * Tau;
                float reach = at.Width * (0.46f + 0.12f * f);

                BendMark m = At(at.SpotX + reach * Cos(turn), foot + f * tall);
                m.Tone = k % 3 == 2 ? BendTone.Air : BendTone.Mist;
                m.Width = 0.3f + 0.16f * f;

                // each blob lies along the coil and reaches its neighbours
                float across = reach * turns * Tau * Sin(turn) / (count - 1f);
                float along = tall / (count - 1f);
                m.Length = m.Width + 2.1f * (float)Math.Sqrt(across * across + along * along);
                m.Angle = Degrees(along, -across);
                m.Behind = Sin(turn) > 0f;
                m.Alpha = strength * (0.5f + 0.45f * f);
                into.Add(m);
            }
        }

        private static void Release(float t, float left, BendFrame at, List<BendMark> into)
        {
            const int count = 24;
            for (int k = 0; k < count; k++)
            {
                int side = k % 2 == 0 ? 1 : -1;
                float p = EaseOut(t / 0.55f);
                float away = 1.5f + 1.1f * Noise(k);
                float wave = 4f * p + Noise(k + 5) * 2f;

                BendMark m = At(at.SpotX + side * ((0.06f + 0.36f * Noise(k + 11)) * at.Width + away * p),
                                at.SpotY + (Noise(k + 23) - 0.5f) * at.Height * 0.7f
                                         + p * (0.3f + 0.6f * Noise(k + 31)) + 0.16f * Sin(wave) * p);
                m.Tone = k % 5 == 4 ? BendTone.Air : BendTone.Mist;
                m.Width = Lerp(0.42f, 0.2f, p);
                m.Length = Lerp(0.55f, 1.25f, p);
                m.Angle = side * (14f + 18f * Cos(wave) * p);
                m.Behind = k % 3 == 0;
                m.Alpha = 0.85f * Clamp01(t / 0.04f) * Clamp01(left / 0.4f);
                into.Add(m);
            }
        }

        // ------------------------------------------------------------------
        // Small helpers
        // ------------------------------------------------------------------

        private static BendMark At(float x, float y)
        {
            BendMark m = new BendMark();
            m.Part = BendPart.Cloud;
            m.X = x;
            m.Y = y;
            return m;
        }

        /// <summary>A fixed number from 0 to 1 for each blob, so a move looks loose but never flickers.</summary>
        private static float Noise(int k)
        {
            double v = Math.Sin((k + 1) * 12.9898) * 43758.5453;
            return (float)(v - Math.Floor(v));
        }

        private static float Clamp01(float v) { return v < 0f ? 0f : v > 1f ? 1f : v; }
        private static float Lerp(float a, float b, float t) { return a + (b - a) * t; }
        private static float Sin(float a) { return (float)Math.Sin(a); }
        private static float Cos(float a) { return (float)Math.Cos(a); }
        private static float Degrees(float y, float x) { return (float)(Math.Atan2(y, x) * 180.0 / Math.PI); }

        private static float EaseOut(float t)
        {
            float u = 1f - Clamp01(t);
            return 1f - u * u * u;
        }

        private static float EaseInOut(float t)
        {
            return (1f - Cos(Clamp01(t) * Tau * 0.5f)) * 0.5f;
        }
    }
}
