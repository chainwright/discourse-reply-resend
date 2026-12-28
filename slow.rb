# Test-only: holds a reply between "looks valid" and "saved", the way a loaded server would. Copied into config/initializers.
Rails.application.config.after_initialize do
  DiscourseEvent.on(:validate_post) do |post|
    s = post.raw.to_s[/hold(\d+)s/, 1]
    sleep s.to_i if s
  end
end
