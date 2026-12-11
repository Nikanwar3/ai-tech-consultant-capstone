import { describe, expect, it } from 'vitest';
import { classifyEmail } from '../src/classify';

describe('classifyEmail', () => {
  it('classifies a how-to question', () => {
    const kind = classifyEmail({
      subject: 'How do I change my site logo?',
      body: 'Can you explain how to upload a new logo image in the admin panel?',
    });
    expect(kind).toBe('how_to');
  });

  it('classifies a new project request', () => {
    const kind = classifyEmail({
      subject: 'New membership site',
      body: 'We are looking to build a new membership directory for local chiropractors.',
    });
    expect(kind).toBe('new_project');
  });

  it('classifies a refund request', () => {
    const kind = classifyEmail({
      subject: 'Please refund my payment',
      body: 'You overcharged me this month and I want my money back as soon as possible.',
    });
    expect(kind).toBe('refund_request');
  });

  it('classifies an angry complaint', () => {
    const kind = classifyEmail({
      subject: 'This is unacceptable',
      body: 'I am furious — the site has been completely broken for a week and this is the worst experience I have had with any vendor.',
    });
    expect(kind).toBe('complaint');
  });

  it('classifies a quote request', () => {
    const kind = classifyEmail({
      subject: 'Pricing question',
      body: 'Could you send me a quote and an estimate for a 10-location rollout?',
    });
    expect(kind).toBe('quote_request');
  });

  it('classifies a follow-up on old work', () => {
    const kind = classifyEmail({
      subject: 'Checking in',
      body: "Just following up on my ticket from last week — haven't heard back yet.",
    });
    expect(kind).toBe('follow_up');
  });

  it('classifies obvious spam', () => {
    const kind = classifyEmail({
      subject: 'CONGRATULATIONS YOU HAVE WON',
      body: 'Click here now to claim your prize, risk free, act now before this limited time offer expires!',
    });
    expect(kind).toBe('spam_other');
  });

  it('handles multi-part questions by picking the dominant signal', () => {
    const kind = classifyEmail({
      subject: 'Two questions',
      body: 'How do I enable two-factor authentication, and also how can I export a report? Also how do I reset a password?',
    });
    expect(kind).toBe('how_to');
  });

  it('handles non-native-English phrasing for a how-to question', () => {
    const kind = classifyEmail({
      subject: 'question about change color',
      body: 'hello, how i can change the color of my site please, is blue now but i want green',
    });
    expect(kind).toBe('how_to');
  });

  it('is case-insensitive', () => {
    const kind = classifyEmail({
      subject: 'REFUND REFUND REFUND',
      body: 'I WANT MY MONEY BACK IMMEDIATELY, CANCEL MY SUBSCRIPTION',
    });
    expect(kind).toBe('refund_request');
  });

  it('breaks ties using rule priority (spam signals win ties over refund signals)', () => {
    // Exactly one spam phrase and one refund phrase -> equal score of 1 each.
    // spam_other is listed first in RULES, so it should win the tie.
    const kind = classifyEmail({
      subject: 'act now',
      body: 'I want a refund for this.',
    });
    expect(kind).toBe('spam_other');
  });

  it('prefers the kind with strictly more keyword matches regardless of rule order', () => {
    const kind = classifyEmail({
      subject: 'furious and disappointed',
      body: 'This is unacceptable, ridiculous, and the worst experience — I am fed up and done with this. One click here now though.',
    });
    expect(kind).toBe('complaint');
  });

  it('defaults to how_to when nothing matches', () => {
    const kind = classifyEmail({
      subject: 'Hello',
      body: 'Just wanted to say thanks for the great service over the years.',
    });
    expect(kind).toBe('how_to');
  });
});
