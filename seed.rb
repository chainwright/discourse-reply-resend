# A moderator bot, one ordinary month-old bot per case (posting limits are per account), topics to reply in, and the API keys an admin would create.
require "json"
SiteSetting.title = "Retry test"
admin = User.find_by(username: "lead") || User.create!(username: "lead", email: "lead@example.com", password: SecureRandom.hex, active: true, approved: true, admin: true, trust_level: 4)
bots = { "modbot" => true }.map { |n, mod|
  u = User.find_by(username: n) || User.create!(username: n, email: "#{n}@example.com", password: SecureRandom.hex, active: true, approved: true, trust_level: 1)
  u.update!(moderator: mod); u.activate rescue nil
  Group.user_trust_level_change!(u.id, 1); Group.refresh_automatic_groups!
  u }
aged = %w[A C E F G H I J K L M O P Q].map { |c|
  n = "bot#{c.downcase}"
  u = User.find_by(username: n) || User.create!(username: n, email: "#{n}@example.com", password: SecureRandom.hex, active: true, approved: true, trust_level: 1)
  u.update!(created_at: 30.days.ago); Group.user_trust_level_change!(u.id, 1); u }
Group.refresh_automatic_groups!
open_cat = Category.find_by(name: "Help") || Category.create!(name: "Help", user: admin)
held = Category.find_by(name: "Held") || Category.create!(name: "Held", user: admin)
out = { topics: [], held: nil, keys: {} }
mk = ->(cat, t) { PostCreator.create!(admin, title: t, raw: "How do I do this? A question long enough to post, number #{SecureRandom.hex(4)}.", category: cat.id, skip_validations: true).topic_id }
40.times { |i| out[:topics] << mk.(open_cat, "Question number #{i} about the product #{SecureRandom.hex(3)}") }
out[:held] = mk.(held, "Question in a moderated category #{SecureRandom.hex(3)}")
held.reload.update!(reply_posting_review_mode: "everyone")
(bots + aged).each { |u|
  k = ApiKey.create!(user: u, created_by: admin, description: "global #{u.username}", scope_mode: (ApiKey.scope_modes.key?("global") ? "global" : nil)) rescue ApiKey.create!(user: u, created_by: admin, description: "global")
  out[:keys][u.username] = k.key }
g = ApiKey.new(user: aged.find { |b| b.username == 'boti' }, created_by: admin, description: "topics write")
g.scope_mode = "granular" if g.respond_to?(:scope_mode=)
g.api_key_scopes = [ApiKeyScope.new(resource: "topics", action: "write", allowed_parameters: {})]
g.save!
out[:keys]["topics_write"] = g.key
out[:keys]["lead"] = (ApiKey.create!(user: admin, created_by: admin, description: "admin").key)
out[:unique_posts_mins] = SiteSetting.unique_posts_mins
out[:version] = Discourse::VERSION::STRING
out[:staff] = bots.map { |b| [b.username, b.reload.staff?] }.to_h
File.write("/work/seed.json", JSON.pretty_generate(out))
puts JSON.pretty_generate(out.except(:keys))
