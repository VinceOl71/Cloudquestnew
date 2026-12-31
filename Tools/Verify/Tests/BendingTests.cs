using System;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;

namespace CloudQuest.Tests
{
    public class BendingTests
    {
        // a warrior's hand at the origin and a cloud up and to the right of it
        private const float SpotX = 5f, SpotY = 2.5f, Width = 3f, Height = 2f;

        private static readonly BendingMove[] Every = (BendingMove[])Enum.GetValues(typeof(BendingMove));

        private static List<BendMark> At(BendingMove move, float t)
        {
            List<BendMark> marks = new List<BendMark>();
            Bending.Marks(move, t, new BendFrame(0f, 0f, 0f, -0.8f, SpotX, SpotY, Width, Height), marks);
            return marks;
        }

        private static List<BendMark> Of(BendPart part, BendingMove move, float t)
        {
            return At(move, t).Where(m => m.Part == part && m.Alpha > 0.02f).ToList();
        }

        private static float FromSpot(BendMark m)
        {
            return (float)Math.Sqrt((m.X - SpotX) * (m.X - SpotX) + (m.Y - SpotY) * (m.Y - SpotY));
        }

        [Test] public void EachCloud_HasItsOwnMove()
        {
            CloudType[] types = (CloudType[])Enum.GetValues(typeof(CloudType));
            Assert.AreEqual(types.Length, types.Select(t => Bending.MoveFor(t)).Distinct().Count());
        }

        [Test] public void ChangingBackFromAStorm_WindsItDown() { Assert.AreEqual(BendingMove.Settle, Bending.MoveForChange(CloudType.Cumulonimbus, CloudType.Cumulus)); Assert.AreEqual(BendingMove.Spiral, Bending.MoveForChange(CloudType.Cumulus, CloudType.Cumulonimbus)); Assert.AreEqual(BendingMove.Sweep, Bending.MoveForChange(CloudType.Cumulus, CloudType.Stratus)); }

        [Test] public void Stream_LeavesTheHand_AndReachesTheSpot([Values(BendingMove.Roll, BendingMove.Sweep, BendingMove.Rise, BendingMove.Pull, BendingMove.Spiral)] BendingMove move)
        {
            BendMark first = Of(BendPart.Stream, move, Bending.Throws + 0.02f).OrderBy(m => m.X).First();
            Assert.Less(Math.Abs(first.X) + Math.Abs(first.Y), 0.6f, "starts at the hand");
            Assert.Less(Of(BendPart.Stream, move, Bending.Arrives).Min(FromSpot), 0.5f, "arrives at the spot");
        }

        [Test] public void Stream_ArrivesBeforeAnyCloudHasFormed() { Assert.Less(Bending.Arrives, 0.25f); Assert.Greater(Bending.Arrives, Bending.Throws); }

        [Test] public void Mist_WindsUpAroundTheWarrior_BeforeTheThrow()
        {
            List<BendMark> early = Of(BendPart.Stance, BendingMove.Roll, 0.03f), late = Of(BendPart.Stance, BendingMove.Roll, Bending.Throws);
            Assert.Greater(late.Max(m => m.Y), early.Max(m => m.Y));
            Assert.IsTrue(late.Any(m => m.Behind) && late.Any(m => !m.Behind), "it goes round him, not just over him");
        }

        [Test] public void Cumulus_RollsInwardIntoABall()
        {
            float start = Of(BendPart.Cloud, BendingMove.Roll, 0.16f).Average(m => FromSpot(m));
            float end = Of(BendPart.Cloud, BendingMove.Roll, 0.42f).Average(m => FromSpot(m));
            Assert.Less(end, start * 0.6f);
        }

        [Test] public void Stratus_SweepsFlatAcrossTheWholeSpot()
        {
            List<BendMark> marks = new List<BendMark>();
            for (float t = Bending.Arrives; t < Bending.Seconds(BendingMove.Sweep); t += 0.02f) marks.AddRange(Of(BendPart.Cloud, BendingMove.Sweep, t));
            Assert.Greater(marks.Max(m => m.X) - marks.Min(m => m.X), Width * 0.85f);
            Assert.Less(marks.Max(m => m.Y) - marks.Min(m => m.Y), Height * 0.6f);
        }

        [Test] public void Cirrus_ShootsThinStreaksUp()
        {
            List<BendMark> early = Of(BendPart.Cloud, BendingMove.Rise, Bending.Arrives + 0.02f), late = Of(BendPart.Cloud, BendingMove.Rise, Bending.Arrives + 0.2f);
            Assert.Greater(late.Average(m => m.Y), early.Average(m => m.Y) + 0.5f);
            Assert.IsTrue(late.All(m => m.Width < m.Length * 0.25f));
        }

        [Test] public void Nimbus_PullsDarkMistAndDropletsTogether()
        {
            List<BendMark> early = Of(BendPart.Cloud, BendingMove.Pull, 0.16f), late = Of(BendPart.Cloud, BendingMove.Pull, 0.42f);
            Assert.IsTrue(early.Any(m => m.Tone == BendTone.Rain) && early.Any(m => m.Tone == BendTone.Water));
            Assert.Less(late.Average(m => FromSpot(m)), early.Average(m => FromSpot(m)));
        }

        [Test] public void MistIsGathered_ByTheTimeTheCloudIsFinished([Values(BendingMove.Roll, BendingMove.Pull)] BendingMove move)
        {
            // a cloud takes 0.45 s to form
            foreach (BendMark m in Of(BendPart.Cloud, move, 0.44f)) { Assert.Less(Math.Abs(m.X - SpotX), Width * 0.5f); Assert.Less(Math.Abs(m.Y - SpotY), Height * 0.5f); }
            Assert.Greater(Of(BendPart.Cloud, move, Bending.CloudWaits).Average(m => FromSpot(m)), 0.8f, "still coming in when the cloud starts to show");
        }

        [Test] public void Cirrus_StreaksBendOver_LikeWispsInTheWind()
        {
            float early = Of(BendPart.Cloud, BendingMove.Rise, Bending.Arrives + 0.05f).Average(m => m.Angle), late = Of(BendPart.Cloud, BendingMove.Rise, Bending.Arrives + 0.22f).Average(m => m.Angle);
            Assert.Greater(early, 55f); Assert.Less(late, 35f);
        }

        [Test] public void Storm_SpiralClimbsToTheTopWithTheTower()
        {
            float early = Of(BendPart.Cloud, BendingMove.Spiral, 0.4f).Max(m => m.Y), middle = Of(BendPart.Cloud, BendingMove.Spiral, 0.8f).Max(m => m.Y), late = Of(BendPart.Cloud, BendingMove.Spiral, 1.45f).Max(m => m.Y);
            Assert.Less(early, middle); Assert.Less(middle, late);
            Assert.AreEqual(SpotY + Height * 0.5f, late, 0.4f);
        }

        [Test] public void Storm_SpiralReadsAsOneRibbon_AcrossTheFrontOfTheTower()
        {
            // a soft blob shows over about 60% of its length, so neighbours have to overlap by that much
            List<BendMark> front = Of(BendPart.Cloud, BendingMove.Spiral, 1f);
            for (int i = 1; i < front.Count; i++)
            {
                if (front[i].Behind || front[i - 1].Behind) continue;
                Assert.Less(Math.Abs(front[i].X - front[i - 1].X), 0.6f * front[i].Length, "gap at blob " + i);
            }
        }

        [Test] public void Storm_SettlingWindsDown() => Assert.Less(Of(BendPart.Cloud, BendingMove.Settle, 0.8f).Max(m => m.Y), Of(BendPart.Cloud, BendingMove.Settle, 0.25f).Max(m => m.Y));

        [Test] public void Removing_StreamsAwayFromTheSpot()
        {
            float early = Of(BendPart.Cloud, BendingMove.Release, 0.05f).Average(m => FromSpot(m)), late = Of(BendPart.Cloud, BendingMove.Release, 0.4f).Average(m => FromSpot(m));
            Assert.Greater(late, early + 0.8f);
            Assert.IsEmpty(Of(BendPart.Stream, BendingMove.Release, Bending.Arrives), "nothing is thrown at a cloud being removed");
        }

        [Test] public void EveryMove_StaysInBounds_AndEnds([ValueSource(nameof(Every))] BendingMove move)
        {
            for (float t = 0f; t < Bending.Seconds(move); t += 0.01f)
            {
                List<BendMark> marks = At(move, t);
                Assert.LessOrEqual(marks.Count, Bending.MostMarks);
                foreach (BendMark m in marks)
                {
                    Assert.IsFalse(float.IsNaN(m.X) || float.IsNaN(m.Y) || float.IsNaN(m.Angle));
                    Assert.That(m.Alpha, Is.InRange(0f, 1f));
                    Assert.Greater(m.Width, 0f); Assert.Greater(m.Length, 0f);
                }
            }
            Assert.IsTrue(At(move, Bending.Seconds(move) - 0.005f).All(m => m.Alpha < 0.1f), "fades out rather than cutting off");
            Assert.IsEmpty(At(move, Bending.Seconds(move)));
        }

        [Test] public void Warrior_RaisesThenThrusts_ThenLetsGo() { Assert.AreEqual(BendingPose.Raise, Bending.PoseAt(BendingMove.Roll, 0f)); Assert.AreEqual(BendingPose.Thrust, Bending.PoseAt(BendingMove.Roll, Bending.Arrives)); Assert.AreEqual(BendingPose.None, Bending.PoseAt(BendingMove.Roll, 0.6f)); }
        [Test] public void Warrior_KeepsLifting_WhileTheTowerClimbs() { Assert.AreEqual(BendingPose.Raise, Bending.PoseAt(BendingMove.Spiral, 0.7f)); Assert.AreEqual(BendingPose.None, Bending.PoseAt(BendingMove.Spiral, 1.3f)); }
        [Test] public void Warrior_PullsBack_WhenRemoving() { Assert.AreEqual(BendingPose.Thrust, Bending.PoseAt(BendingMove.Release, 0f)); Assert.AreEqual(BendingPose.Raise, Bending.PoseAt(BendingMove.Release, 0.25f)); }
    }
}
